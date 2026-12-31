"""System utilities — lock screen, etc.

Uses threading.Timer for delayed operations so the main thread is never blocked.
"""

import ctypes
import io
import sys
import threading

from logger import log

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass


def _do_lock():
    """Actually lock the workstation. Called directly or via Timer."""
    print("🔒 Securing the workstation...")
    ctypes.windll.user32.LockWorkStation()


def lock_screen(delay=0):
    """Lock the Windows workstation.

    Args:
        delay: Seconds to wait before locking. If 0, locks immediately.
               Uses threading.Timer so the main thread is NOT blocked.

    Returns:
        True on success (or scheduled successfully), False on error.
    """
    try:
        if delay > 0:
            print(f"🔒 Screen will lock in {delay} seconds...")
            timer = threading.Timer(delay, _do_lock)
            timer.daemon = True
            timer.start()
            log.info("Scheduled screen lock in %d seconds", delay)
        else:
            _do_lock()
            log.info("Screen locked immediately")
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Error locking screen: %s", e)
        return False
