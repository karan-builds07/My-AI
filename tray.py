"""My AI — System Tray Application Entry Point.

Provides a non-intrusive system tray icon with quick-launch options for
Text Mode and Voice Mode, eliminating the need to open a terminal manually.

Requirements:
    pip install pystray pillow

Usage:
    python tray.py
"""

import os
import subprocess
import sys
import threading


def _get_icon():
    """Load the app icon, with fallback to a generated placeholder."""
    try:
        from PIL import Image

        icon_path = os.path.join(os.path.dirname(__file__), "assets", "myai.ico")
        if os.path.exists(icon_path):
            return Image.open(icon_path)
        # Fallback: generate a simple colored square icon
        img = Image.new("RGB", (64, 64), color=(30, 144, 255))  # Dodger blue
        return img
    except ImportError:
        # Pillow not installed — generate minimal icon without it
        return None


def _launch_mode(script_name: str):
    """Launch a My AI mode in a new console window."""
    python = sys.executable
    script = os.path.join(os.path.dirname(__file__), script_name)
    subprocess.Popen(
        [python, script],
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )


def _run_text_mode(icon, item):
    """Launch text mode in a new terminal window."""
    threading.Thread(target=_launch_mode, args=("main.py",), daemon=True).start()


def _run_voice_mode(icon, item):
    """Launch voice mode in a new terminal window."""
    threading.Thread(target=_launch_mode, args=("live_call.py",), daemon=True).start()


def _quit(icon, item):
    """Stop the tray icon and exit."""
    icon.stop()


def main():
    import importlib.util

    if importlib.util.find_spec("pystray") is None:
        print("pystray is not installed. Run: pip install pystray pillow")
        print("Falling back to launching text mode directly...")
        _launch_mode("main.py")
        return

    from pystray import Icon, Menu, MenuItem

    icon_image = _get_icon()
    if icon_image is None:
        print("Could not load icon image. Launching text mode directly.")
        _launch_mode("main.py")
        return

    menu = Menu(
        MenuItem("💬  Text Mode", _run_text_mode, default=True),
        MenuItem("🎙️  Voice Mode", _run_voice_mode),
        Menu.SEPARATOR,
        MenuItem("❌  Exit My AI", _quit),
    )

    tray = Icon(
        name="My AI",
        icon=icon_image,
        title="My AI — Local Desktop Assistant",
        menu=menu,
    )

    print("My AI tray icon started. Right-click the system tray icon to open.")
    tray.run()


if __name__ == "__main__":
    main()
