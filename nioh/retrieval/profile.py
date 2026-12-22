"""Local-only long-term preferences, habit extraction and routing analysis."""

import json
import re
import sqlite3
from datetime import UTC, datetime
from threading import Lock

from ..knowledge.rolls import canonical
from .builds import objective
from .intent import topic

RECALL = re.compile(
    r"老样子|照旧|跟上次一样|和上次一样|按我(?:的)?习惯|按习惯|上次那套|常用配装|我常用的配装|照上次"
)
CLEAR_CMD = re.compile(r"(?:清除|清空|删除|忘掉|忘记|重置).{0,10}(?:长期记忆|记忆|偏好|习惯)")
COMMAND = re.compile(r"记住|记一下|记下|以后|今后|之后|默认|长期")
STYLES = ("武士", "忍者")


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def empty_profile():
    return {
        "preferences": {"style": "", "allow_amulet": None, "graces": []},
        "habits": {
            "total": 0,
            "builds": 0,
            "goals": {},
            "styles": {},
            "graces": {},
            "topics": {},
            "modes": {},
        },
        "last_build": None,
        "routing": {
            "turns": 0,
            "requested": 0,
            "used": {},
            "fallback": 0,
            "local_intent": 0,
            "online": 0,
            "recent": [],
        },
        "updated": "",
    }


def _bump(counts, key):
    if key:
        counts[key] = counts.get(key, 0) + 1


def recall_requested(question):
    return bool(RECALL.search(canonical(question)))


def build_recall_question(last_build):
    if not isinstance(last_build, dict) or not last_build.get("goal"):
        return ""
    q = f"给我一套{last_build['goal']}最高的配装"
    if last_build.get("style") in STYLES:
        q += f" {last_build['style']}风格"
    if last_build.get("allow_amulet") is False:
        q += " 不要勾玉"
    graces = [g for g in last_build.get("graces") or [] if isinstance(g, str) and g]
    if graces:
        q += " 带" + "和".join(graces)
    return q


def apply_preferences(question, preferences, known_graces=()):
    """Append stored preferences to a build question without overriding explicit wording."""
    if not preferences:
        return question, []
    applied = []
    if preferences.get("style") in STYLES and not re.search("武士|忍者", question):
        question += f" {preferences['style']}风格"
        applied.append(f"风格 {preferences['style']}")
    if preferences.get("allow_amulet") is False and "勾玉" not in question:
        question += " 不要勾玉"
        applied.append("不带勾玉")
    chosen = [
        g for g in preferences.get("graces") or [] if isinstance(g, str) and g in known_graces
    ]
    if chosen and "恩宠" not in question and not any(g in question for g in known_graces):
        question += " 带" + "和".join(chosen)
        applied.append("恩宠 " + "、".join(chosen))
    return question, applied


def parse_command(question, known_graces=()):
    q = canonical(question).strip()
    if len(q) > 120:
        return None
    if CLEAR_CMD.search(q):
        return {"action": "clear"}
    if not COMMAND.search(q):
        return None
    command = {"action": "set"}
    match = re.search(r"(?:记住|记一下|记下|以后|今后|之后|默认|长期).{0,24}?(武士|忍者)", q)
    if match and not re.search(
        r"(?:不要|不用|别用|不玩|不喜欢|别玩).{0,6}" + re.escape(match.group(1)), q
    ):
        command["style"] = match.group(1)
    if "勾玉" in q:
        if re.search(
            r"(?:不要|不带|别带|不用|不爱带).{0,6}勾玉|勾玉.{0,4}(?:不要|不带|别带|不用)",
            q,
        ):
            command["allow_amulet"] = False
        elif re.search(r"(?:要|带|用|保留).{0,6}勾玉", q):
            command["allow_amulet"] = True
    mentioned = [g for g in known_graces if g in q]
    if re.search(r"(?:不要|不带|别带|少带|不用|不玩)恩宠", q):
        command["remove_graces"] = list(known_graces)
    elif mentioned:
        negative = re.search(
            r"(?:不要|不带|别带|少带|不用|不玩).{0,2}(?:"
            + "|".join(re.escape(g) for g in mentioned)
            + ")",
            q,
        )
        if negative:
            command["remove_graces"] = mentioned
        else:
            command["graces"] = mentioned
    if set(command) == {"action"}:
        return None
    return command


def describe(preferences):
    parts = []
    if preferences.get("style") in STYLES:
        parts.append("默认风格 " + preferences["style"])
    if preferences.get("allow_amulet") is False:
        parts.append("默认不带勾玉")
    elif preferences.get("allow_amulet") is True:
        parts.append("默认带勾玉")
    if preferences.get("graces"):
        parts.append("常用恩宠 " + "、".join(preferences["graces"]))
    return "、".join(parts)


def memory_result(mode, text, trace, data):
    return {
        "answer": text,
        "mode": mode,
        "sources": [],
        "trace": trace,
        "basis": {
            "回答方式": mode,
            "长期记忆": {
                "偏好": data["preferences"],
                "上次配装": data.get("last_build"),
            },
            "推导": trace,
            "证据": [],
            "限制": [
                "长期记忆仅保存在本机 data/profile.sqlite，不发送给外部模型。",
                "可随时在“记忆”页或说“清除长期记忆”删除；对话记录独立保存。",
            ],
        },
    }


class ProfileStore:
    """SQLite store for per-user preferences, habits, routing stats and feedback."""

    def __init__(self, path=":memory:"):
        self.lock = Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("CREATE TABLE IF NOT EXISTS profiles(user TEXT PRIMARY KEY, data TEXT)")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS feedback("
            "user TEXT, session TEXT, turn INTEGER, verdict TEXT, mode TEXT, tool TEXT, "
            "goal TEXT, created TEXT, PRIMARY KEY(user, session, turn))"
        )
        self.db.commit()

    def _load(self, user):
        with self.lock:
            row = self.db.execute("SELECT data FROM profiles WHERE user=?", (user,)).fetchone()
        data = empty_profile()
        if row:
            try:
                stored = json.loads(row[0])
            except (ValueError, TypeError):
                stored = {}
            for key in ("preferences", "habits", "routing"):
                if isinstance(stored.get(key), dict):
                    data[key].update(stored[key])
            data["last_build"] = stored.get("last_build")
            data["updated"] = stored.get("updated", "")
        return data

    def _save(self, user, data):
        data["updated"] = now()
        with self.lock, self.db:
            self.db.execute(
                "INSERT INTO profiles(user,data) VALUES(?,?) "
                "ON CONFLICT(user) DO UPDATE SET data=excluded.data",
                (user, json.dumps(data, ensure_ascii=False)),
            )

    def preferences(self, user):
        data = self._load(user)
        return {
            "style": data["preferences"].get("style", ""),
            "allow_amulet": data["preferences"].get("allow_amulet"),
            "graces": list(data["preferences"].get("graces") or []),
            "last_build": data.get("last_build"),
        }

    def set_preferences(self, user, patch, known_graces=()):
        data = self._load(user)
        prefs = data["preferences"]
        if "style" in patch:
            if patch["style"] not in ("", *STYLES):
                raise ValueError("默认风格仅支持自动、武士、忍者")
            prefs["style"] = patch["style"]
        if "allow_amulet" in patch:
            value = patch["allow_amulet"]
            if value not in (None, True, False):
                raise TypeError("allow_amulet 仅支持 true / false / null")
            prefs["allow_amulet"] = value
        if "graces" in patch:
            graces = patch["graces"]
            if (
                not isinstance(graces, list)
                or len(graces) > 4
                or any(not isinstance(g, str) or not 0 < len(g) <= 40 for g in graces)
                or any(g not in known_graces for g in graces)
            ):
                raise ValueError("graces 需为最多 4 个已收录恩宠名")
            prefs["graces"] = list(dict.fromkeys(graces))
        self._save(user, data)
        return self.view(user)

    def clear(self, user):
        with self.lock, self.db:
            self.db.execute("DELETE FROM profiles WHERE user=?", (user,))
            self.db.execute("DELETE FROM feedback WHERE user=?", (user,))
        return self.view(user)

    def intercept(self, user, question, known_graces=()):
        """Handle explicit memory commands and recall when no saved build exists."""
        command = parse_command(question, known_graces)
        if command:
            if command["action"] == "clear":
                self.clear(user)
                return memory_result(
                    "记忆已清除",
                    "已清除本机长期记忆（偏好、习惯、路由分析与反馈）；对话记录不受影响。",
                    ["长期记忆 · 已清除"],
                    self._load(user),
                )
            data = self._load(user)
            prefs = data["preferences"]
            if "style" in command:
                prefs["style"] = command["style"]
            if "allow_amulet" in command:
                prefs["allow_amulet"] = command["allow_amulet"]
            if "graces" in command:
                for grace in command["graces"]:
                    if grace not in prefs["graces"]:
                        prefs["graces"].append(grace)
            for grace in command.get("remove_graces", []):
                if grace in prefs["graces"]:
                    prefs["graces"].remove(grace)
            self._save(user, data)
            summary = describe(prefs) or "尚未设置新的偏好"
            return memory_result(
                "记忆已更新",
                f"已记住你的长期偏好：{summary}。之后配装会按这些偏好补全未明确指定的风格/勾玉/恩宠；"
                "说“老样子”可复用上次配装；可在“记忆”页查看或清除。",
                ["长期记忆 · " + summary],
                self._load(user),
            )
        if recall_requested(question) and not self._load(user).get("last_build"):
            return memory_result(
                "记忆提示",
                "还没有可复用的配装记忆。先完成一次配装试算（或设置默认偏好），之后说“老样子”即可复用。",
                ["长期记忆 · 尚无上次配装"],
                self._load(user),
            )
        return None

    def observe(self, user, question, result, known_graces=()):
        """Extract habits and routing facts from one completed assistant turn (local only)."""
        data = self._load(user)
        habits = data["habits"]
        routing = data["routing"]
        steps = (result.get("debug") or {}).get("steps") or []
        mode = result.get("mode", "")
        goal = ""
        style = ""
        allow_amulet = None
        graces = []
        requested = False
        router_used = ""
        router_state = ""
        local_intent = False
        for step in steps:
            stage = step.get("stage")
            inputs = step.get("input") if isinstance(step.get("input"), dict) else {}
            output = step.get("output") if isinstance(step.get("output"), dict) else {}
            if stage == "候选排序":
                goal = inputs.get("目标") or goal
                style = inputs.get("风格") or style
                if isinstance(inputs.get("允许勾玉"), bool):
                    allow_amulet = inputs["允许勾玉"]
                spec = inputs.get("指定恩宠")
                if isinstance(spec, list):
                    graces = [g for g in spec if isinstance(g, str)]
                elif isinstance(spec, str) and spec not in ("不限", ""):
                    graces = [spec]
            elif stage == "意图路由":
                requested = True
                router_state = step.get("state", "")
                used = output.get("采用")
                if isinstance(used, dict):
                    router_used = used.get("tool", "")
                    goal = used.get("goal") or goal
                    style = used.get("style") or style
            elif stage == "意图推断":
                local_intent = True
        if not goal:
            try:
                target = objective(question)
            except (ValueError, TypeError):
                target = None
            if target:
                goal = target[0]
                style = style or target[1]
        if not style:
            match = re.search("武士|忍者", canonical(question))
            if match:
                style = match.group(0)
        if not graces:
            graces = [g for g in known_graces if g in question]
        if allow_amulet is None:
            try:
                target = objective(question)
            except (ValueError, TypeError):
                target = None
            allow_amulet = target[2] if target else None
        habits["total"] += 1
        _bump(habits["modes"], mode)
        _bump(habits["topics"], topic(question)[0])
        if goal:
            _bump(habits["goals"], goal)
        if style:
            _bump(habits["styles"], style)
        for grace in graces:
            _bump(habits["graces"], grace)
        if mode == "配装试算":
            habits["builds"] += 1
            if goal:
                data["last_build"] = {
                    "goal": goal,
                    "style": style
                    or ("忍者" if goal.startswith(("忍术", "忍具", "幻术")) else "武士"),
                    "allow_amulet": bool(allow_amulet) if allow_amulet is not None else True,
                    "graces": graces,
                    "at": now(),
                }
        routing["turns"] += 1
        if requested:
            routing["requested"] += 1
        key = (
            "未调用"
            if not requested
            else router_used or ("未启用" if router_state == "未启用" else "未采用")
        )
        _bump(routing["used"], key)
        if (result.get("debug") or {}).get("fallback"):
            routing["fallback"] += 1
        if local_intent:
            routing["local_intent"] += 1
        basis = result.get("basis") or {}
        if isinstance(basis.get("联网检索"), dict) and basis["联网检索"].get("在线"):
            routing["online"] += 1
        recent = {
            "at": now(),
            "topic": topic(question)[0],
            "mode": mode,
            "router": key,
            "goal": goal,
            "fallback": bool((result.get("debug") or {}).get("fallback")),
        }
        routing["recent"] = [*routing["recent"][-19:], recent]
        self._save(user, data)

    def feedback(self, user, session, turn, verdict, mode="", tool="", goal=""):
        if verdict not in ("up", "down"):
            raise ValueError("verdict 仅支持 up / down")
        with self.lock, self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO feedback(user,session,turn,verdict,mode,tool,goal,created) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (user, session, int(turn), verdict, mode, tool, goal, now()),
            )

    def _feedback_summary(self, user):
        with self.lock:
            rows = self.db.execute(
                "SELECT verdict, mode, tool FROM feedback WHERE user=?", (user,)
            ).fetchall()
        summary = {"up": 0, "down": 0, "by_mode": {}, "by_tool": {}}
        for verdict, mode, tool in rows:
            summary[verdict] += 1
            mode_key = mode or "未标注"
            tool_key = tool or "无模型路由"
            for bucket, key in ((summary["by_mode"], mode_key), (summary["by_tool"], tool_key)):
                entry = bucket.setdefault(key, {"up": 0, "down": 0})
                entry[verdict] += 1
        return summary

    def _suggestions(self, data, feedback):
        out = []
        routing = data["routing"]
        habits = data["habits"]
        prefs = data["preferences"]
        if routing["fallback"]:
            out.append(
                f"意图路由有 {routing['fallback']} 次回退/未采用，已沿用规则解析；可检查模型配置或路由提示词。"
            )
        if routing["local_intent"]:
            out.append(
                f"本地意图接手 {routing['local_intent']} 次（路由 free_answer 后由本地关联词作答）；"
                "高频主题可考虑固化为正式目标。"
            )
        if habits["topics"]:
            top, count = max(habits["topics"].items(), key=lambda item: item[1])
            if count >= 2:
                out.append(f"高频主题「{top}」出现 {count} 次；可优先补充该主题的资料或样例。")
        if habits["styles"]:
            top, count = max(habits["styles"].items(), key=lambda item: item[1])
            if count >= 2 and not prefs.get("style"):
                out.append(
                    f"你更常问「{top}」风格（{count} 次）；可在上方把默认风格设为「{top}」。"
                )
        if habits["goals"]:
            top, count = max(habits["goals"].items(), key=lambda item: item[1])
            if count >= 2:
                out.append(f"最常关注的配装目标是「{top}」（{count} 次）。")
        if feedback["down"]:
            worst = max(feedback["by_mode"].items(), key=lambda item: item[1]["down"])
            out.append(
                f"收到 {feedback['down']} 次“没帮助”；其中模式「{worst[0]}」负反馈最多，可点“调试”查看该轮路由与证据。"
            )
        if not out:
            out.append("记录还不多；继续使用后会逐步提取习惯与路由特征。")
        return out

    def view(self, user):
        data = self._load(user)
        feedback = self._feedback_summary(user)
        prefs = {**data["preferences"], "graces": list(data["preferences"].get("graces") or [])}
        return {
            "preferences": prefs,
            "last_build": data.get("last_build"),
            "habits": data["habits"],
            "routing": data["routing"],
            "feedback": feedback,
            "suggestions": self._suggestions(data, feedback),
            "updated": data.get("updated", ""),
        }
