from __future__ import annotations

import argparse
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .engine import SaviourEngine


PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = PROJECT_ROOT / "web"
DEFAULT_DB = PROJECT_ROOT / "data" / "saviour.db"


class SaviourServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], engine: SaviourEngine) -> None:
        super().__init__(address, SaviourHandler)
        self.engine = engine


class SaviourHandler(BaseHTTPRequestHandler):
    server: SaviourServer

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        try:
            if path.startswith("/api/sessions/") and path.endswith("/summary"):
                session_id = path.split("/")[3]
                self._json(HTTPStatus.OK, self.server.engine.summary(session_id))
                return
            self._serve_asset(path)
        except ValueError as exc:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            body = self._read_json()
            if path == "/api/sessions":
                self._json(HTTPStatus.CREATED, self.server.engine.create_session())
                return
            parts = path.strip("/").split("/")
            if len(parts) == 4 and parts[0] == "api" and parts[1] == "sessions":
                session_id = parts[2]
                action = parts[3]
                if action == "assessment":
                    self._json(
                        HTTPStatus.OK,
                        self.server.engine.submit_assessment(session_id, body.get("answers", {})),
                    )
                    return
                if action == "start":
                    self._json(HTTPStatus.OK, self.server.engine.start_simulation(session_id))
                    return
                if action == "reply":
                    self._json(
                        HTTPStatus.OK,
                        self.server.engine.reply_to_simulation(session_id, str(body.get("answer", ""))),
                    )
                    return
            self._json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
        except (ValueError, KeyError, TypeError) as exc:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def _serve_asset(self, path: str) -> None:
        target_name = "index.html" if path in {"/", "/index.html"} else path.lstrip("/")
        target = (WEB_ROOT / target_name).resolve()
        if WEB_ROOT.resolve() not in target.parents and target != WEB_ROOT.resolve():
            self._json(HTTPStatus.FORBIDDEN, {"error": "Invalid asset path."})
            return
        if not target.exists() or not target.is_file():
            self._json(HTTPStatus.NOT_FOUND, {"error": "File not found."})
            return
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict[str, object]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("Request body must be a JSON object.")
        return parsed

    def _json(self, status: HTTPStatus, payload: dict[str, object]) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format_string: str, *args: object) -> None:
        print("[SAVIOUR]", format_string % args)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the SAVIOUR 5.0 MVP web app.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--db", default=str(DEFAULT_DB))
    args = parser.parse_args()

    engine = SaviourEngine(args.db)
    server = SaviourServer((args.host, args.port), engine)
    print(f"SAVIOUR 5.0 is running at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping SAVIOUR 5.0.")
    finally:
        server.server_close()
