import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from time import perf_counter
from urllib.parse import parse_qs, urlsplit

from ..knowledge import store
from ..models.deepseek import DeepSeek
from ..recognition.screenshot import MAX_BYTES, recognize
from ..retrieval.chain import Assistant
from ..retrieval.dialogue import Sessions

ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/debug.js": ("debug.js", "text/javascript"),
    "/gear.js": ("gear.js", "text/javascript"),
    "/editor.js": ("editor.js", "text/javascript"),
    "/hills.svg": ("hills.svg", "image/svg+xml"),
}


def create(assistant, port=8733, reload_config=False, database=":memory:"):
    sessions = Sessions(assistant.remote.history, database)
    gear = assistant.gear
    config_lock = Lock()

    def refresh():
        if not reload_config:
            return True
        with config_lock:
            try:
                provider = DeepSeek.load()
            except SystemExit:
                return False
            if not assistant.remote.unchanged(provider):
                assistant.remote = provider
                assistant.stats.update(
                    effort=provider.effort,
                    history_turns=provider.history,
                    model=provider.model
                    if provider.active
                    else ("Ollama" if assistant.model else ""),
                )
                sessions.limit = provider.history
        return True

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def allowed(self):
            host = f"127.0.0.1:{self.server.server_port}"
            return (
                self.headers.get("Host") == host
                and self.headers.get("Origin", "http://" + host) == "http://" + host
            )

        def reply(self, value, status=200, mime="application/json"):
            if not isinstance(value, bytes):
                serialized = json.dumps(value, ensure_ascii=False)
                if assistant.remote.sensitive(serialized):
                    serialized = '{"error":"sensitive content blocked"}'
                    status = 422
                value = serialized.encode()
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(value)))
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(value)

        def do_GET(self):
            if not self.allowed():
                return self.reply({}, 403)
            url = urlsplit(self.path)
            if url.path == "/api/equipment":
                return self.reply(gear.options())
            if url.path == "/api/status":
                if not refresh():
                    return self.reply({"error": "配置无效"}, 503)
                return self.reply(assistant.stats)
            if url.path == "/api/graph":
                q = parse_qs(url.query).get("q", [""])[0][:100]
                return self.reply(assistant.graph.lookup(q))
            if url.path in ASSETS:
                name, mime = ASSETS[url.path]
                return self.reply(store.checked("nioh/web/" + name).read_bytes(), mime=mime)
            self.reply({}, 404)

        def do_POST(self):
            if not self.allowed():
                return self.reply({}, 403)
            if self.path not in (
                "/api/ask",
                "/api/search",
                "/api/reset",
                "/api/history",
                "/api/loadout",
                "/api/affixes",
                "/api/match",
                "/api/ocr",
            ):
                return self.reply({}, 404)
            if not refresh():
                return self.reply({"error": "配置无效"}, 503)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if self.path == "/api/ocr":
                    if not 0 < size <= MAX_BYTES or self.headers.get_content_type() not in (
                        "image/png",
                        "image/jpeg",
                        "image/webp",
                    ):
                        return self.reply({}, 415)
                    try:
                        lines = recognize(self.rfile.read(size))
                    except ValueError:
                        return self.reply({}, 400)
                    except (RuntimeError, ImportError, OSError):
                        return self.reply({}, 503)
                    if any(assistant.remote.sensitive(r["text"]) for r in lines):
                        return self.reply({}, 422)
                    return self.reply({"lines": lines})
                limit = 65536 if self.path in ("/api/loadout", "/api/match") else 8192
                if not 0 < size <= limit or self.headers.get_content_type() != "application/json":
                    raise ValueError
                params = json.loads(self.rfile.read(size))
                if not isinstance(params, dict):
                    raise TypeError
                token = params.get("session", "")
                if not isinstance(token, str) or len(token) > 64:
                    raise ValueError
                if self.path == "/api/history":
                    return self.reply(sessions.history(token, params.get("preview") is True))
                if self.path == "/api/loadout":
                    return self.reply(gear.evaluate(params.get("style"), params.get("choices")))
                if self.path == "/api/match":
                    lines = params.get("lines", [])
                    if assistant.remote.sensitive(json.dumps(lines, ensure_ascii=False)):
                        return self.reply({}, 422)
                    return self.reply(
                        gear.suggest(
                            params.get("style"), params.get("slot"), params.get("id"), lines
                        )
                    )
                if self.path == "/api/affixes":
                    query, tag = params.get("query", ""), params.get("tag", "")
                    if not isinstance(query, str) or not isinstance(tag, str) or len(query) > 100:
                        raise ValueError
                    if assistant.remote.sensitive(query):
                        return self.reply({}, 422)
                    return self.reply(gear.find(tag, query))
                if self.path == "/api/reset":
                    sessions.clear(token)
                    return self.reply({"cleared": True})
                q = params.get("question", "")
                source = params.get("source", "all")
                required = params.get("required", [])
                online = params.get("online", False)
                if (
                    not isinstance(q, str)
                    or not 0 < len(q.strip()) <= 500
                    or source not in ("all", "wiki", "local", "catalog", "free")
                    or not isinstance(online, bool)
                    or (source == "free" and (required or self.path != "/api/ask"))
                    or not isinstance(required, list)
                    or len(required) > 8
                    or not all(isinstance(s, str) and 0 < len(s) <= 60 for s in required)
                ):
                    raise ValueError
            except (ValueError, TypeError):
                return self.reply({"error": "请检查问题、来源和筛选条件"}, 400)
            if any(assistant.remote.sensitive(value) for value in [q, *required]):
                return self.reply({"error": "疑似密钥，已拦截。若为真密钥请更换。"}, 422)
            params = {"question": q.strip(), "source": source, "required": required}
            if self.path == "/api/search":
                return self.reply(assistant.index.search(**params))
            params["online"] = online
            started = perf_counter()
            token, history, memory = sessions.read_context(token, q)
            read_ms = round((perf_counter() - started) * 1000, 3)
            result = assistant.chain.invoke(
                {
                    **params,
                    "history": history,
                    "memory": memory,
                    "started": started,
                    "read_ms": read_ms,
                }
            )
            if assistant.remote.sensitive(json.dumps(result, ensure_ascii=False)):
                return self.reply({}, 422)
            sessions.append(token, history, q.strip(), result)
            self.reply({**result, "session": token})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    try:
        app = Assistant(store.load(), DeepSeek.load())
    except FileNotFoundError:
        raise SystemExit("请先运行 scripts/dev/run.ps1 sync")
    db = store.checked("data/conversations.sqlite")
    for suffix in ("-journal", "-wal", "-shm"):
        store.checked("data/conversations.sqlite" + suffix)
    with create(app, reload_config=True, database=db) as server:
        print("http://127.0.0.1:8733", flush=True)
        server.serve_forever()
