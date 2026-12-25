"""Keyboard and mouse control session handling."""

import sys

import mss
from pynput.keyboard import Controller as Keyboard, Key, KeyCode
from pynput.mouse import Button, Controller as Mouse

from phoneremote.system_control import open_target, power, primary_monitor

kb = Keyboard()
mouse = Mouse()

BUTTONS = {
    "left": Button.left,
    "right": Button.right,
    "middle": Button.middle,
}

ALIASES = {
    "win": "cmd",
    "pageup": "page_up",
    "pagedown": "page_down",
    "del": "delete",
    "volup": "media_volume_up",
    "voldown": "media_volume_down",
    "mute": "media_volume_mute",
    "playpause": "media_play_pause",
    "next": "media_next",
    "prev": "media_previous",
    "printscreen": "print_screen",
}


def to_key(name: object):
    """Convert a key name from the browser into a pynput key object."""
    raw = str(name)
    low = ALIASES.get(raw.lower(), raw.lower())
    if hasattr(Key, low):
        return getattr(Key, low)
    if len(low) == 1:
        # Windows: use virtual-key code so shortcuts like Ctrl+C work on any layout.
        if sys.platform == "win32" and low.isascii() and low.isalnum():
            return KeyCode.from_vk(ord(low.upper()))
        return low
    raise ValueError(f"unknown key {raw}")


def get_button(name: object) -> Button:
    """Resolve a mouse button name to a pynput Button."""
    key = str(name)
    if key not in BUTTONS:
        raise ValueError(f"unknown button {key}")
    return BUTTONS[key]


class Session:
    """Tracks held keys/buttons for one phone connection and executes commands."""

    def __init__(self) -> None:
        self.keys: list = []
        self.buttons: set[Button] = set()

    def release_all(self) -> None:
        """Release any held keys or mouse buttons when the phone disconnects."""
        for key in reversed(self.keys):
            kb.release(key)
        for btn in self.buttons:
            mouse.release(btn)
        self.keys.clear()
        self.buttons.clear()

    def handle(self, m: dict) -> None:
        """Execute a single control command sent from the phone."""
        cmd = m.get("t")

        if cmd == "move":
            mouse.move(int(m["x"]), int(m["y"]))
        elif cmd == "scroll":
            mouse.scroll(int(m.get("x", 0)), int(m.get("y", 0)))
        elif cmd == "click":
            btn = get_button(m.get("b", "left"))
            count = max(1, min(int(m.get("n", 1)), 3))
            mouse.click(btn, count)
        elif cmd == "button":
            btn = get_button(m.get("b", "left"))
            if m["down"]:
                mouse.press(btn)
                self.buttons.add(btn)
            else:
                mouse.release(btn)
                self.buttons.discard(btn)
        elif cmd == "key":
            # Chord: press in order, then release in reverse order.
            keys = [to_key(k) for k in m["keys"][:6]]
            pressed = []
            try:
                for key in keys:
                    kb.press(key)
                    pressed.append(key)
            finally:
                for key in reversed(pressed):
                    kb.release(key)
        elif cmd == "hold":
            key = to_key(m["key"])
            if m["down"]:
                if key not in self.keys:
                    kb.press(key)
                    self.keys.append(key)
            elif key in self.keys:
                kb.release(key)
                self.keys.remove(key)
        elif cmd == "text":
            for i, line in enumerate(str(m["s"])[:5000].split("\n")):
                if i:
                    kb.tap(Key.enter)
                if line:
                    kb.type(line)
        elif cmd == "zoom":
            with kb.pressed(Key.ctrl):
                mouse.scroll(0, int(m["y"]))
        elif cmd == "tapat":
            # Tap on the mirrored screen using normalized 0..1 coordinates.
            x = max(0.0, min(1.0, float(m["x"])))
            y = max(0.0, min(1.0, float(m["y"])))
            with mss.mss() as sct:
                mon = primary_monitor(sct)
            mouse.position = (
                mon["left"] + int(x * mon["width"]),
                mon["top"] + int(y * mon["height"]),
            )
            mouse.click(get_button(m.get("b", "left")))
        elif cmd == "open":
            open_target(str(m["target"]).strip(), str(m.get("kind", "app")))
        elif cmd == "power":
            power(str(m["action"]))
        else:
            raise ValueError("unknown command")
