"""Application startup for PhoneRemote."""

from phoneremote import auth, config
from phoneremote.routes import create_app


def main() -> None:
    """Start the PhoneRemote Flask development server."""
    config.enable_dpi_awareness()
    app = create_app()
    print("\n=== PhoneRemote is running ===")
    print("On your phone (same Wi-Fi or Bluetooth PAN), open one of these in Chrome:")
    for ip in config.local_ips():
        print(f"    http://{ip}:{config.PORT}")
    print(f"PIN: {auth.PIN}\nKeep this window open. Press Ctrl+C to stop.\n", flush=True)
    app.run(host="0.0.0.0", port=config.PORT, debug=False, use_reloader=False, threaded=True)
