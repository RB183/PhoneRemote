"""OS-level actions: launching targets, power controls, and screen capture."""

import ctypes
import io
import os
import subprocess
import sys
import webbrowser
from urllib.parse import quote_plus

import mss
from PIL import Image


def primary_monitor(sct) -> dict:
    """Return the primary monitor bounds from an mss instance."""
    return sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]


def open_target(target: str, kind: str) -> None:
    """Open a website, Google search, app, file, or folder on the computer."""
    if not target:
        return
    if kind == "url":
        if "://" not in target:
            if "." in target and " " not in target:
                target = "https://" + target
            else:
                target = "https://www.google.com/search?q=" + quote_plus(target)
        if not target.lower().startswith(("http://", "https://")):
            raise ValueError("only web addresses here")
        webbrowser.open(target)
    elif sys.platform == "win32":
        # No shell, avoiding command injection.
        os.startfile(os.path.expandvars(target))
    elif sys.platform == "darwin":
        cmd = ["open", target] if os.path.exists(target) else ["open", "-a", target]
        subprocess.Popen(cmd)
    else:
        cmd = ["xdg-open", target] if os.path.exists(target) else [target]
        subprocess.Popen(cmd)


def power(action: str) -> None:
    """Run Windows power actions like lock, sleep, or shut down."""
    if sys.platform == "win32":
        if action == "lock":
            ctypes.windll.user32.LockWorkStation()
        elif action == "sleep":
            ctypes.windll.powrprof.SetSuspendState(0, 0, 0)
        elif action == "shutdown":
            subprocess.Popen(["shutdown", "/s", "/t", "30"])
        elif action == "cancel":
            subprocess.Popen(["shutdown", "/a"])
        else:
            raise ValueError("unknown action")
    else:
        raise ValueError("power controls are Windows only")


def grab(width: int) -> bytes:
    """Capture the primary monitor and encode it as a fast JPEG."""
    # mss uses thread-local GDI handles on Windows, so create per thread call.
    with mss.mss() as sct:
        shot = sct.grab(primary_monitor(sct))
    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    img.thumbnail((width, width))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=55)
    return out.getvalue()
