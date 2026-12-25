"""PIN management and per-IP brute-force lockout."""

import hmac
import secrets
import time

from phoneremote import config

# Tracks wrong PIN tries per IP: ip -> (failure_count, locked_until_timestamp)
failures: dict[str, tuple[int, float]] = {}


def load_pin() -> str:
    """Read the saved 6-digit PIN, or create a new random one if none exists."""
    if config.PIN_FILE.exists():
        pin = config.PIN_FILE.read_text(encoding="utf-8").strip()
        if pin:
            return pin
    pin = f"{secrets.randbelow(10**6):06d}"
    config.PIN_FILE.write_text(pin, encoding="utf-8")
    return pin


PIN = load_pin()


def check_pin(ip: str | None, given: object) -> bool:
    """Verify the PIN and temporarily lock an IP for 60s after 5 wrong tries."""
    key = ip or "unknown"
    now = time.time()
    count, until = failures.get(key, (0, 0.0))
    if now < until:
        return False

    if hmac.compare_digest(str(given).encode("utf-8"), PIN.encode("utf-8")):
        failures.pop(key, None)
        return True

    count += 1
    if count >= config.PIN_MAX_FAILURES:
        failures[key] = (0, now + config.PIN_LOCK_SECONDS)
    else:
        failures[key] = (count, 0.0)
    return False
