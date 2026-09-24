"""Media playback controls via Windows Virtual Key simulation.

Controls system-wide media: volume, play/pause, next/previous track.
"""

import ctypes
import io
import sys
import time

from logger import log

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass

user32 = ctypes.windll.user32

# Windows Virtual Key Codes for media control
VK_VOLUME_UP = 0xAF
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_MUTE = 0xAD
VK_MEDIA_PLAY_PAUSE = 0xB3
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002


def _press_key(vk_code):
    """Simulate a single key press and release using Windows API."""
    user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY, 0)
    time.sleep(0.05)
    user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)


def volume_up(steps=5):
    """Increase system volume. Each step = ~2% increase."""
    try:
        print(f"🔊 Turning volume up ({steps} steps)...")
        for _ in range(steps):
            _press_key(VK_VOLUME_UP)
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Volume up error: %s", e)
        return False


def volume_down(steps=5):
    """Decrease system volume. Each step = ~2% decrease."""
    try:
        print(f"🔉 Turning volume down ({steps} steps)...")
        for _ in range(steps):
            _press_key(VK_VOLUME_DOWN)
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Volume down error: %s", e)
        return False


def mute_toggle():
    """Toggle system mute on/off."""
    try:
        print("🔇 Toggling mute...")
        _press_key(VK_VOLUME_MUTE)
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Mute error: %s", e)
        return False


def play_pause():
    """Toggle play/pause for the active media player."""
    try:
        print("⏯️ Toggling play/pause...")
        _press_key(VK_MEDIA_PLAY_PAUSE)
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Play/pause error: %s", e)
        return False


def next_track():
    """Skip to the next track."""
    try:
        print("⏭️ Skipping to next track...")
        _press_key(VK_MEDIA_NEXT_TRACK)
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Next track error: %s", e)
        return False


def prev_track():
    """Go back to the previous track."""
    try:
        print("⏮️ Going to previous track...")
        _press_key(VK_MEDIA_PREV_TRACK)
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Previous track error: %s", e)
        return False
