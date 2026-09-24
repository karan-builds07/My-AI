"""Screen capture utility.

Takes screenshots and saves them to the user's Pictures/Screenshots folder.
"""

import datetime
import io
import os
import sys

# pyrefly: ignore [missing-import, untyped-import]
import pyautogui

from config import SCREENSHOTS_DIR
from logger import log

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass


def take_screenshot():
    """Capture a screenshot and save to Pictures/Screenshots.

    Returns:
        (success: bool, filename_or_error: str)
    """
    try:
        # 1. Generate a unique timestamp for the file name
        timestamp = datetime.datetime.now().astimezone().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"screenshot_{timestamp}.png"

        # 2. Make sure the folder exists
        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

        # 3. Combine the folder path and the file name
        save_path = os.path.join(SCREENSHOTS_DIR, filename)

        # 5. Take the screenshot and save it
        print("📸 Snapping screenshot and saving to Pictures\\Screenshots...")
        screenshot = pyautogui.screenshot()
        screenshot.save(save_path)

        log.info("Screenshot saved: %s", save_path)
        return True, filename
    except Exception as e:  # noqa: BLE001
        log.error("Screenshot error: %s", e)
        return False, str(e)
