import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from ..knowledge import store
from ..retrieval.chain import Assistant

ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/hills.svg": ("hills.svg", "image/svg+xml"),
}


def create(assistant, port=8733):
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
                value = json.dumps(value, ensure_ascii=False).encode()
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
            if self.path not in ("/api/ask", "/api/search"):
                return self.reply({}, 404)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 8192 or self.headers.get_content_type() != "application/json":
                    raise ValueError
                params = json.loads(self.rfile.read(size))
                if not isinstance(params, dict):
                    raise TypeError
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
            params = {"question": q.strip(), "source": source, "required": required}
            if self.path == "/api/search":
                return self.reply(assistant.index.search(**params))
            self.reply(assistant.chain.invoke(params))

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    try:
        app = Assistant(store.load())
    except FileNotFoundError:
        raise SystemExit("请先运行 scripts/dev/run.ps1 sync")
    with create(app) as server:
        print("http://127.0.0.1:8733", flush=True)
        server.serve_forever()
