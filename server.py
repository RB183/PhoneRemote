"""PhoneRemote: control this computer from a phone browser on the same Wi-Fi."""
import asyncio, ctypes, hmac, io, json, os, secrets, socket, subprocess, sys, time, webbrowser
from pathlib import Path

if sys.platform == "win32":          # make screen and mouse coordinates agree on scaled displays
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass

from aiohttp import web, WSMsgType
from pynput.keyboard import Controller as Keyboard, Key, KeyCode
from pynput.mouse import Controller as Mouse, Button
import mss
MSS = getattr(mss, "MSS", None) or mss.mss
from PIL import Image

# Set up basic paths, server port, and max file upload size (2 GB)
HERE = Path(__file__).resolve().parent
PIN_FILE = HERE / "pin.txt"
UPLOADS = Path.home() / "Downloads" / "PhoneRemote"
PORT = int(os.environ.get("PORT", 8765))
MAX_UPLOAD = 2 * 1024**3

# Keyboard/mouse controllers and friendly key name aliases
kb, mouse = Keyboard(), Mouse()
BUTTONS = {"left": Button.left, "right": Button.right, "middle": Button.middle}
ALIASES = {"win": "cmd", "pageup": "page_up", "pagedown": "page_down", "del": "delete",
           "volup": "media_volume_up", "voldown": "media_volume_down", "mute": "media_volume_mute",
           "playpause": "media_play_pause", "next": "media_next", "prev": "media_previous",
           "printscreen": "print_screen"}
failures = {}                        # tracks wrong PIN tries per IP: ip -> (count, locked_until)

def load_pin():
    """Read the saved 6-digit PIN, or create a new random one if none exists."""
    if PIN_FILE.exists():
        pin = PIN_FILE.read_text().strip()
        if pin: return pin
    pin = f"{secrets.randbelow(10**6):06d}"
    PIN_FILE.write_text(pin)
    return pin
PIN = load_pin()

def check_pin(ip, given):
    """Verify the PIN and temporarily lock an IP for 60s after 5 wrong tries."""
    count, until = failures.get(ip, (0, 0))
    if time.time() < until: return False
    if hmac.compare_digest(str(given).encode(), PIN.encode()):
        failures.pop(ip, None); return True
    count += 1
    failures[ip] = (0, time.time() + 60) if count >= 5 else (count, 0)
    return False

def to_key(name):
    """Convert a key name from the browser into a pynput key object."""
    name = str(name)
    low = ALIASES.get(name.lower(), name.lower())
    if hasattr(Key, low): return getattr(Key, low)
    if len(low) == 1:
        # Windows: use the virtual-key code so shortcuts such as Ctrl+C work on any layout
        if sys.platform == "win32" and low.isascii() and low.isalnum():
            return KeyCode.from_vk(ord(low.upper()))
        return low
    raise ValueError(f"unknown key {name}")

class Session:
    """Keeps track of held keys/buttons for one phone connection and runs its commands."""
    def __init__(self):
        self.keys, self.buttons = [], set()

    def release_all(self):
        """Let go of any held keys or mouse buttons if the phone disconnects."""
        for k in reversed(self.keys): kb.release(k)
        for b in self.buttons: mouse.release(b)
        self.keys, self.buttons = [], set()

    def handle(self, m):
        """Run a single control command sent from the phone."""
        t = m.get("t")
        if t == "move": mouse.move(int(m["x"]), int(m["y"]))
        elif t == "scroll": mouse.scroll(int(m.get("x", 0)), int(m.get("y", 0)))
        elif t == "click": mouse.click(BUTTONS[m.get("b", "left")], max(1, min(int(m.get("n", 1)), 3)))
        elif t == "button":
            b = BUTTONS[m.get("b", "left")]
            if m["down"]: mouse.press(b); self.buttons.add(b)
            else: mouse.release(b); self.buttons.discard(b)
        elif t == "key":                      # a chord: press in order, release in reverse
            keys = [to_key(k) for k in m["keys"][:6]]
            done = []
            try:
                for k in keys: kb.press(k); done.append(k)
            finally:
                for k in reversed(done): kb.release(k)
        elif t == "hold":                     # for games and window switching
            k = to_key(m["key"])
            if m["down"]:
                if k not in self.keys: kb.press(k); self.keys.append(k)
            elif k in self.keys:
                kb.release(k); self.keys.remove(k)
        elif t == "text":
            for i, line in enumerate(str(m["s"])[:5000].split("\n")):
                if i: kb.tap(Key.enter)
                if line: kb.type(line)
        elif t == "zoom":
            with kb.pressed(Key.ctrl): mouse.scroll(0, int(m["y"]))
        elif t == "tapat":                    # tap on the mirrored screen (0..1 coordinates)
            with MSS() as s: mon = s.monitors[1]
            mouse.position = (mon["left"] + int(float(m["x"]) * mon["width"]),
                              mon["top"] + int(float(m["y"]) * mon["height"]))
            mouse.click(BUTTONS[m.get("b", "left")])
        elif t == "open": open_target(str(m["target"]).strip(), str(m.get("kind", "app")))
        elif t == "power": power(m["action"])
        else: raise ValueError("unknown command")

def open_target(target, kind):
    """Open a website, Google search, app, file, or folder on the computer."""
    if not target: return
    if kind == "url":
        if "://" not in target:
            if "." in target and " " not in target: target = "https://" + target
            else:
                from urllib.parse import quote_plus
                target = "https://www.google.com/search?q=" + quote_plus(target)
        if not target.lower().startswith(("http://", "https://")):
            raise ValueError("only web addresses here")
        webbrowser.open(target)
    elif sys.platform == "win32":
        os.startfile(os.path.expandvars(target))      # no shell, so no command injection
    elif sys.platform == "darwin":
        subprocess.Popen(["open", target] if os.path.exists(target) else ["open", "-a", target])
    else:
        subprocess.Popen(["xdg-open", target] if os.path.exists(target) else [target])

def power(action):
    """Run Windows power actions like lock, sleep, or shut down."""
    if sys.platform != "win32": raise ValueError("power controls are Windows only")
    if action == "lock": ctypes.windll.user32.LockWorkStation()
    elif action == "sleep": ctypes.windll.powrprof.SetSuspendState(0, 0, 0)
    elif action == "shutdown": subprocess.Popen(["shutdown", "/s", "/t", "30"])
    elif action == "cancel": subprocess.Popen(["shutdown", "/a"])
    else: raise ValueError("unknown action")

def grab(width):
    """Take a screenshot of the main monitor and shrink it to a fast JPEG."""
    with MSS() as s:
        shot = s.grab(s.monitors[1])
    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    img.thumbnail((width, width))
    out = io.BytesIO(); img.save(out, "JPEG", quality=55)
    return out.getvalue()

async def ws_handler(request):
    """Handle the live WebSocket connection for mouse, keyboard, and screen view."""
    ws = web.WebSocketResponse(heartbeat=15, max_msg_size=64 * 1024)
    await ws.prepare(request)
    session, authed = Session(), False
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT: continue
            try:
                m = json.loads(msg.data)
                if not authed:
                    authed = m.get("t") == "auth" and check_pin(request.remote, m.get("pin"))
                    await ws.send_json({"t": "auth", "ok": authed})
                    if not authed: break
                elif m.get("t") == "frame":
                    width = max(320, min(int(m.get("w", 960)), 1920))
                    await ws.send_bytes(await asyncio.to_thread(grab, width))
                else:
                    session.handle(m)
            except Exception as e:
                await ws.send_json({"t": "error", "msg": str(e)[:200]})
    finally:
        session.release_all()
    return ws

async def upload(request):
    """Receive a file from the phone and save it in Downloads/PhoneRemote."""
    if not check_pin(request.remote, request.headers.get("X-Pin", "")):
        return web.Response(status=403)
    reader = await request.multipart()
    part = await reader.next()
    if part is None or not part.filename: return web.Response(status=400)
    name = os.path.basename(part.filename.replace("\\", "/"))
    name = "".join(c for c in name if c.isalnum() or c in " ._-()").strip(" .") or "file"
    UPLOADS.mkdir(parents=True, exist_ok=True)
    dest = UPLOADS / name
    n = 1
    while dest.exists():
        dest = UPLOADS / f"{Path(name).stem} ({n}){Path(name).suffix}"; n += 1
    size = 0
    with open(dest, "wb") as f:
        while chunk := await part.read_chunk(1 << 16):
            size += len(chunk)
            if size > MAX_UPLOAD:
                f.close(); dest.unlink(); return web.Response(status=413)
            f.write(chunk)
    return web.json_response({"saved": str(dest)})

async def index(_):
    """Serve the phone remote web page."""
    return web.FileResponse(HERE / "static" / "index.html")

def local_ips():
    """Find the computer's local Wi-Fi IP addresses so the phone can connect."""
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1)); ips.append(s.getsockname()[0]); s.close()
    except OSError: pass
    try:
        ips += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError: pass
    return [ip for ip in dict.fromkeys(ips) if not ip.startswith("127.")] or ["127.0.0.1"]

def main():
    app = web.Application()
    app.add_routes([web.get("/", index), web.get("/ws", ws_handler), web.post("/upload", upload)])
    print("\n=== PhoneRemote is running ===")
    print("On your phone (same Wi-Fi), open one of these in Chrome:")
    for ip in local_ips(): print(f"    http://{ip}:{PORT}")
    print(f"PIN: {PIN}\nKeep this window open. Press Ctrl+C to stop.\n", flush=True)
    web.run_app(app, host="0.0.0.0", port=PORT, print=None)

if __name__ == "__main__":
    main()
