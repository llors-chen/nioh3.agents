import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import parse_qs, urlsplit

from ..knowledge import store
from ..models.deepseek import DeepSeek
from ..retrieval.chain import Assistant
from ..retrieval.dialogue import Sessions

ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/hills.svg": ("hills.svg", "image/svg+xml"),
}


def create(assistant, port=8733, reload_config=False):
    sessions = Sessions(assistant.remote.history)
    config_lock = Lock()

    def refresh():
        nonlocal sessions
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
                    history_turns=provider.history,
                    model=provider.model
                    if provider.active
                    else ("Ollama" if assistant.model else ""),
                )
                sessions = Sessions(provider.history)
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
            if self.path not in ("/api/ask", "/api/search", "/api/reset"):
                return self.reply({}, 404)
            if not refresh():
                return self.reply({"error": "配置无效"}, 503)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 8192 or self.headers.get_content_type() != "application/json":
                    raise ValueError
                params = json.loads(self.rfile.read(size))
                if not isinstance(params, dict):
                    raise TypeError
                token = params.get("session", "")
                if not isinstance(token, str) or len(token) > 64:
                    raise ValueError
                if self.path == "/api/reset":
                    sessions.clear(token)
                    return self.reply({"cleared": True})
                q = params.get("question", "")
                source = params.get("source", "all")
                required = params.get("required", [])
                if (
                    not isinstance(q, str)
                    or not 0 < len(q.strip()) <= 500
                    or source not in ("all", "wiki", "local")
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
            token, history = sessions.read(token)
            result = assistant.chain.invoke({**params, "history": history})
            sessions.append(token, history, q.strip(), result)
            self.reply({**result, "session": token})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    try:
        app = Assistant(store.load(), DeepSeek.load())
    except FileNotFoundError:
        raise SystemExit("请先运行 scripts/dev/run.ps1 sync")
    with create(app, reload_config=True) as server:
        print("http://127.0.0.1:8733", flush=True)
        server.serve_forever()
