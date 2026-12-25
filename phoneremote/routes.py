"""HTTP and WebSocket route handlers for PhoneRemote using Flask."""

import json
import os
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_from_directory
from flask_sock import Sock
from simple_websocket import ConnectionClosed

from phoneremote import auth, config
from phoneremote.input_control import Session
from phoneremote.system_control import grab


def _sanitize_filename(raw_name: str) -> str:
    """Strip directory components and unsafe characters from an uploaded filename."""
    base = os.path.basename(raw_name.replace("\\", "/"))
    cleaned = "".join(c for c in base if c.isalnum() or c in " ._-()").strip(" .")
    return cleaned or "file"


def _unique_dest(directory: Path, filename: str) -> Path:
    """Return a non-colliding destination path inside directory."""
    dest = directory / filename
    stem = Path(filename).stem
    suffix = Path(filename).suffix
    index = 1
    while dest.exists():
        dest = directory / f"{stem} ({index}){suffix}"
        index += 1
    return dest


def create_app() -> Flask:
    """Create and configure the Flask application and WebSocket routes."""
    app = Flask(
        __name__,
        static_folder=str(config.STATIC_DIR),
        static_url_path="/static",
    )
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD
    sock = Sock(app)

    @app.get("/")
    def index() -> Response:
        """Serve the phone remote web page."""
        return send_from_directory(config.STATIC_DIR, "index.html")

    @app.post("/upload")
    def upload() -> Response:
        """Receive a file from the phone and save it in Downloads/PhoneRemote."""
        if not auth.check_pin(request.remote_addr, request.headers.get("X-Pin", "")):
            return Response(status=403)

        file = request.files.get("file")
        if file is None or not file.filename:
            return Response(status=400)

        filename = _sanitize_filename(file.filename)
        config.UPLOADS.mkdir(parents=True, exist_ok=True)
        dest = _unique_dest(config.UPLOADS, filename)

        size = 0
        oversized = False
        try:
            with open(dest, "wb") as f:
                while chunk := file.stream.read(1 << 16):
                    size += len(chunk)
                    if size > config.MAX_UPLOAD:
                        oversized = True
                        break
                    f.write(chunk)
        except Exception:
            dest.unlink(missing_ok=True)
            raise

        if oversized:
            dest.unlink(missing_ok=True)
            return Response(status=413)

        return jsonify({"saved": str(dest)})

    @sock.route("/ws")
    def ws_handler(ws) -> None:
        """Handle the live WebSocket connection for mouse, keyboard, and screen view."""
        session = Session()
        authed = False
        remote_ip = request.remote_addr

        try:
            while True:
                data = ws.receive()
                if data is None:
                    break
                if not isinstance(data, str):
                    continue
                try:
                    m = json.loads(data)
                    if not authed:
                        authed = m.get("t") == "auth" and auth.check_pin(remote_ip, m.get("pin"))
                        ws.send(json.dumps({"t": "auth", "ok": authed}))
                        if not authed:
                            break
                    elif m.get("t") == "frame":
                        width = max(320, min(int(m.get("w", 960)), 1920))
                        ws.send(grab(width))
                    else:
                        session.handle(m)
                except Exception as exc:
                    try:
                        ws.send(json.dumps({"t": "error", "msg": str(exc)[:200]}))
                    except ConnectionClosed:
                        break
        except ConnectionClosed:
            pass
        finally:
            session.release_all()

    return app
