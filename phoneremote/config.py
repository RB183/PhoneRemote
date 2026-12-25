"""Configuration, paths, and network helpers for PhoneRemote."""

import ctypes
import os
import socket
import sys
from pathlib import Path


def enable_dpi_awareness() -> None:
    """Make screen and mouse coordinates agree on scaled Windows displays."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass


HERE = Path(__file__).resolve().parent.parent
STATIC_DIR = HERE / "static"
PIN_FILE = HERE / "pin.txt"
UPLOADS = Path.home() / "Downloads" / "PhoneRemote"
PORT = int(os.environ.get("PORT", 8765))
MAX_UPLOAD = 2 * 1024**3

PIN_LOCK_SECONDS = 60
PIN_MAX_FAILURES = 5


def local_ips() -> list[str]:
    """Find the computer's local Wi-Fi IP addresses so the phone can connect."""
    ips: list[str] = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ips.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        ips += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    return [ip for ip in dict.fromkeys(ips) if not ip.startswith("127.")] or ["127.0.0.1"]
