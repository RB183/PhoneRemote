# PhoneRemote

Use your phone as a wireless mouse, keyboard, and remote control for your computer—right from your phone's web browser. You don't need to install any app on your phone.

## What You Can Do
- **Touchpad & Mouse:** Move the cursor, tap to click, scroll, zoom, drag, and switch windows with simple finger gestures.
- **Keyboard:** Type directly from your phone (including autocorrect), use shortcuts (Copy, Paste, Undo, etc.), function keys (`F1`–`F12`), and a number pad.
- **Sound & Slides:** Control volume, mute, play/pause media, seek, and control presentations (great for PowerPoint or slideshows).
- **Browser Tabs & Windows:** Open/close/switch tabs, go back/forward, snap windows, or switch desktops.
- **Open Apps & Websites:** Open any website, search Google, launch common Windows apps, or save your favorite apps/folders as quick buttons.
- **Game Pad:** On-screen holdable keys (`W`, `A`, `S`, `D`, arrow keys, Space, Shift, Ctrl) for simple games.
- **Live Screen View:** See your computer screen on your phone and tap anywhere on it to click.
- **Send Files & Power Controls:** Send files from your phone straight to your computer's `Downloads/PhoneRemote` folder, and lock, sleep, or shut down your Windows PC.

## How to Start
1. Install **Python 3** (`python.org/downloads` on Windows, with **"Add python.exe to PATH"** checked).
2. Install the required packages and start the Flask development server:
   ```bash
   pip install -r requirements.txt
   python server.py
   ```
3. Connect your phone and computer to the **same Wi-Fi**, or pair them via **Bluetooth** (enable Bluetooth tethering / PAN on your phone or computer so both share a local network IP).
4. If your firewall prompts you, allow access on **Private networks**.
5. Open Chrome (or any browser) on your phone, visit the `http://...` address shown in the terminal, and enter the **6-digit PIN**.
6. *(Optional)* In Chrome, tap the menu and choose **Add to Home screen** so it feels like a real app.

> **Platform notes:** Quick app buttons, window shortcuts, and power controls are built for Windows. On **macOS**, grant **Accessibility** and **Screen Recording** permissions. On **Linux**, an **X11** session is required.

## Touchpad Gestures
| Gesture | What it does |
|---|---|
| 1-finger drag / tap | Move mouse / left click |
| 2-finger tap | Right click |
| 2-finger drag / pinch | Scroll / zoom |
| 3-finger tap | Middle click |
| Tap, then touch and drag | Drag or select text/items |
| 3 fingers swipe up / down | Show all windows / show desktop |
| 3 fingers swipe left / right | Switch between open windows |

## Common Problems & Fixes
- **The page won't load on my phone:** Make sure both devices are on the same Wi-Fi or Bluetooth PAN, your network is set to **Private**, and no VPN is turned on.
- **Clicks don't work in some apps:** Programs running as Administrator ignore input from normal apps. If you need to control those, run `python server.py` from an elevated terminal.
- **Some games ignore keys:** A few games block simulated keyboard input.
- **Forgot or want a new PIN:** Delete the `pin.txt` file in this folder and restart the server. It will create a new 6-digit PIN for you.

## Safety Note
Anyone who has your PIN can control your computer. The connection is not encrypted, so **only use this on your own home Wi-Fi, personal hotspot, or Bluetooth PAN**—never on public Wi-Fi, and do not expose port `8765` to the internet. Close the server terminal when you are done.
