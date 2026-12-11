"""Run the local GIKI Guide browser UI: python local_web.py"""
from __future__ import annotations
import argparse
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import bot

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "web"

def create_server(port=8765):
    libraries = {scope: bot.Library(scope=scope) for scope in ("undergraduate", "graduate")}
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    sources = [{k: row.get(k) for k in ("title", "url", "edition", "scope", "page_count")} for row in manifest if row.get("status") == "ok"]
    capacity = threading.BoundedSemaphore(2)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass  # Questions and keys never enter request logs.

        def allowed(self):
            try:
                return urlsplit("http://" + self.headers.get("Host", "")).hostname in {"localhost", "127.0.0.1"}
            except ValueError:
                return False

        def reply(self, status, body, content_type="application/json; charset=utf-8"):
            data = json.dumps(body, ensure_ascii=False).encode() if isinstance(body, (dict, list)) else body
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            if not self.allowed():
                return self.reply(403, {"error": "Local access only."})
            path = urlsplit(self.path).path
            if path == "/api/status":
                return self.reply(200, {"ready": bool(os.environ.get("GEMINI_API_KEY")), "model": os.environ.get("GEMINI_MODEL", bot.FREE_MODELS[0]), "source_count": len(sources), "pdf_count": sum(bool(s["page_count"]) for s in sources)})
            if path == "/api/sources":
                return self.reply(200, sources)
            files = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"), "/style.css": ("style.css", "text/css; charset=utf-8")}
            if path not in files:
                return self.reply(404, {"error": "Not found."})
            filename, mime = files[path]
            return self.reply(200, (ASSETS / filename).read_bytes(), mime)

        def do_POST(self):
            if not self.allowed():
                return self.reply(403, {"error": "Local access only."})
            origin = self.headers.get("Origin")
            if origin and origin not in {f"http://localhost:{self.server.server_port}", f"http://127.0.0.1:{self.server.server_port}"}:
                return self.reply(403, {"error": "Origin not allowed."})
            if self.path != "/api/chat":
                return self.reply(404, {"error": "Not found."})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 12000:
                    return self.reply(413, {"error": "Please send a shorter question."})
                if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
                    return self.reply(415, {"error": "JSON request required."})
                payload = json.loads(self.rfile.read(length))
                question = payload.get("question", "")
                scope = payload.get("scope", "undergraduate")
                if not isinstance(question, str) or not question.strip() or len(question) > 3000:
                    return self.reply(400, {"error": "Enter a question of 1–3,000 characters."})
                if not isinstance(scope, str) or scope not in libraries:
                    return self.reply(400, {"error": "Choose Undergraduate or Graduate."})
            except (ValueError, TypeError, AttributeError):
                return self.reply(400, {"error": "Invalid request."})
            if not capacity.acquire(blocking=False):
                return self.reply(429, {"error": "Two questions are already running. Please try again shortly."})
            try:
                social = bot.social_reply(question.strip())
                if social:
                    return self.reply(200, social)
                hits = libraries[scope].search(question.strip())
                if not hits:
                    return self.reply(200, {"answer": "I could not verify that in the collected official sources. Please ask the relevant GIKI office.", "sources": [], "model": "Source search"})
                result = bot.generate(question.strip(), hits, scope)
                return self.reply(200, result)
            except RuntimeError as exc:
                return self.reply(503, {"error": str(exc)})
            except Exception:
                return self.reply(500, {"error": "The question could not be completed. Please try again."})
            finally:
                capacity.release()

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = create_server(args.port)
    print(f"GIKI Guide is ready at http://localhost:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
