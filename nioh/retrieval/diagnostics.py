"""Bounded observations of a single request, never raw provider payloads or reasoning."""

import re
from time import perf_counter

from ..models.deepseek import PRIVATE

THINK = re.compile(r"<think\b[^>]*>.*?(?:</think>|$)", re.IGNORECASE | re.DOTALL)

# Fixed-orchestration tool catalogue shown in the debug page. The model does not choose tools.
TOOL_DEFINITIONS = [
    {
        "工具": "Sessions.read",
        "用途": "读取本机长期对话最近窗口；满窗时为较早同主题预留 1 槽",
        "输入": "session、question、limit",
        "输出": "history、历史检索说明",
        "约束": "本机 SQLite 只读；不外发",
    },
    {
        "工具": "resolve",
        "用途": "按指代词与关注主题补全追问",
        "输入": "Index、question、history",
        "输出": "实际检索文本",
        "约束": "含实体或非追问时不改写",
    },
    {
        "工具": "Index.search",
        "用途": "关键词或实体检索，最多 4 条",
        "输入": "question、source、required",
        "输出": "文档列表",
        "约束": "跳表求交；保留来源与必含词",
    },
    {
        "工具": "Index.effects",
        "用途": "按目标短语全量召回证据，不做前四名截断",
        "输入": "phrases、source、required",
        "输出": "排序后的命中文档",
        "约束": "直接试算只使用本轮命中",
    },
    {
        "工具": "retrieve_effects",
        "用途": "归类直接百分比与关联参考并记录排除规则",
        "输入": "Index、question、target、source、run、required",
        "输出": "Evidence、知识检索步骤",
        "约束": "条件、威力、忍具/幻术、属性攻击、武家不并入直接百分比",
    },
    {
        "工具": "recommend",
        "用途": "在证据上联合固定套装、恩宠、十槽和减免排序并核定威力备选",
        "输入": "Loadout、Evidence、target、run",
        "输出": "方案文本、引用、复核信息",
        "约束": "无证据或不合规不推荐；不写用户配装",
    },
    {
        "工具": "Loadout.evaluate",
        "用途": "独立复核逐槽选择、门槛、减免与合计",
        "输入": "style、choices",
        "输出": "entries、sets、totals、combined、reduction",
        "约束": "复核不符即回退；固定套装与恩宠互斥",
    },
    {
        "工具": "context",
        "用途": "选择模型路由并装配系统提示词、历史与证据",
        "输入": "问题、证据、历史、路由约束",
        "输出": "路径、系统提示词、历史检索、预留缓冲",
        "约束": "按隐私与来源规则决定是否外发或本机处理",
    },
    {
        "工具": "DeepSeek",
        "用途": "允许外发时调用官方模型生成最终回答",
        "输入": "question、docs（仅 Wiki）、允许外发的历史",
        "输出": "回答、状态与用量",
        "约束": "本机目录、词条表、私有历史不外发；过滤思考内容",
    },
    {
        "工具": "Ollama",
        "用途": "本机 Ollama 可选生成",
        "输入": "prompt、model",
        "输出": "回答",
        "约束": "仅本机 11434；未配置不调用",
    },
    {
        "工具": "validate",
        "用途": "校验引用与敏感内容并交付最终回答",
        "输入": "answer、docs、run",
        "输出": "最终回答、诊断",
        "约束": "引用越界或缺失、敏感内容时回退",
    },
]


def public_text(text):
    text = THINK.sub("", text)
    if re.search(r"</?think\b|reasoning_content", text, re.IGNORECASE):
        return ""
    return text.strip()


def previews(docs):
    return [
        {
            "编号": n,
            "来源": d["source"],
            "标题": d["section"] or d["title"],
            "内容": d["body"][:1100] + ("…" if len(d["body"]) > 1100 else ""),
        }
        if d["source"] != "local"
        else {"编号": n, "来源": "本机目录，详情不记录"}
        for n, d in enumerate(docs, 1)
    ]


class Run:
    def __init__(self, remote, start=None):
        self.remote = remote
        self.steps = []
        self.start = self.last = start or perf_counter()
        self.corrections = 0
        self.fallback = ""
        self.context = {}
        self.memory = {}
        self.planning = {}
        self.web = {}
        self.profile = {}

    def clean(self, v):
        if isinstance(v, str):
            if PRIVATE.search(v) or self.remote.sensitive(v):
                return "已隐藏敏感或本机信息"
            safe = public_text(v)
            return safe[:1200] + ("…" if len(safe) > 1200 else "")
        if isinstance(v, list):
            return [self.clean(x) for x in v[:16]]
        if isinstance(v, dict):
            return {k: self.clean(x) for k, x in v.items()}
        return v

    def add(self, stage, tool, inputs, output, state="完成"):
        end = perf_counter()
        self.steps.append(
            {
                "stage": stage,
                "tool": tool,
                "ms": round((end - self.last) * 1000, 3),
                "state": state,
                "input": self.clean(inputs),
                "output": self.clean(output),
            }
        )
        self.last = perf_counter()

    def finish(self, mode):
        return {
            "steps": self.steps,
            "totalMs": round((perf_counter() - self.start) * 1000, 3),
            "mode": mode,
            "corrections": self.corrections,
            "fallback": self.fallback,
            "context": self.clean(self.context),
            "limits": [
                "目标改写或配装试算最多一次，保留来源与必含词限制。",
                "意图路由每轮至多一次，只发送问题与固定工具定义，不发送本机资料；无有效计划时沿用规则解析。",
                "每轮最多一次生成请求。超时、空响应或无效引用回退到原始证据，无证据时说明缺口。",
                "配装仅试算，不修改已保存的装备。单件效果与套装件数复核不符时丢弃方案。",
                "本机目录、词条原表和私有历史不发给外部模型。诊断不参与下一轮。",
                "配装目标未识别时不再用改写词条表充当答案；无筛选条件时转由模型基于问题推理，不发送本机资料。",
            ],
        }
