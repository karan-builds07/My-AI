"""App and window control via Windows API.

Provides:
  - switch_window(): Alt+Tab
  - close_window(): Alt+F4 (with self-protection)
  - open_app(name): Launch apps by name with ranked matching
  - is_own_terminal_active(): Check if the active window is our own process
"""

import ctypes
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import winreg

from config import ASSISTANT_NAME
from logger import log

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass

user32 = ctypes.windll.user32

# Windows Virtual Key Codes
VK_MENU = 0x12    # Alt key
VK_TAB = 0x09     # Tab key
VK_F4 = 0x73      # F4 key

KEYEVENTF_KEYUP = 0x0002


def switch_window():
    """Simulate Alt+Tab to switch to the next window."""
    try:
        print("🔄 Switching window (Alt+Tab)...")
        user32.keybd_event(VK_MENU, 0, 0, 0)                   # Alt down
        time.sleep(0.05)
        user32.keybd_event(VK_TAB, 0, 0, 0)                    # Tab down
        time.sleep(0.05)
        user32.keybd_event(VK_TAB, 0, KEYEVENTF_KEYUP, 0)      # Tab up
        time.sleep(0.15)
        user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)     # Alt up
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Window switch error: %s", e)
        return False


def get_active_window_title() -> str:
    """Get the title of the currently focused foreground window."""
    try:
        hwnd = user32.GetForegroundWindow()
        length = user32.GetWindowTextLengthW(hwnd)
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            return buf.value
    except Exception as e:  # noqa: BLE001
        log.debug("Could not get foreground window title: %s", e)
    return ""


def is_own_terminal_active():
    """Check if the currently focused window belongs to our own process.

    Prevents the assistant from Alt+F4-ing itself.
    """
    try:
        hwnd = user32.GetForegroundWindow()
        # Get the PID of the foreground window
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        # Compare with our own PID
        if pid.value == os.getpid():
            return True

        # Also check by window title — terminal windows may spawn child processes
        title = get_active_window_title().lower()
        terminal_indicators = ["antigravity", "python", "gojo", "assistant", "my ai", "live_call", "main.py", "cmd.exe", "powershell", "windows terminal"]
        if ASSISTANT_NAME:
            terminal_indicators.append(ASSISTANT_NAME.lower())
        if any(indicator in title for indicator in terminal_indicators):
            return True
    except Exception as e:  # noqa: BLE001
        log.debug("Could not check foreground window: %s", e)
    return False


def close_window() -> bool:
    """Simulate Alt+F4 to close the active window with IDE and assistant protection."""
    try:
        title = get_active_window_title()
        title_lower = title.lower()
        protected = ["antigravity", "python", "gojo", "powershell", "assistant", "my ai"]
        if ASSISTANT_NAME:
            protected.append(ASSISTANT_NAME.lower())
        if any(p in title_lower for p in protected):
            log.warning("Close window blocked — protected window: '%s'", title)
            print(f"🛡️ Close window blocked — protected window: '{title}'")
            return False

        print("❎ Closing active window (Alt+F4)...")
        user32.keybd_event(VK_MENU, 0, 0, 0)                   # Alt down
        time.sleep(0.05)
        user32.keybd_event(VK_F4, 0, 0, 0)                     # F4 down
        time.sleep(0.05)
        user32.keybd_event(VK_F4, 0, KEYEVENTF_KEYUP, 0)       # F4 up
        time.sleep(0.05)
        user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)     # Alt up
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Close window error: %s", e)
        return False


def force_kill_app(app_name: str) -> bool:
    """Forcefully kill an application and its child processes silently via taskkill.

    Args:
        app_name: Name of the application or process (e.g. 'chrome', 'spotify', 'notepad').

    Returns:
        bool: True if taskkill successfully terminated the process, False otherwise.
    """
    clean_name = app_name.lower().strip()
    target = clean_name.removesuffix(".exe")

    # Check against protected IDE / assistant processes
    protected = ["antigravity", "python", "gojo", "powershell", "assistant", "my ai"]
    if ASSISTANT_NAME:
        protected.append(ASSISTANT_NAME.lower())
    if any(p in target for p in protected):
        log.warning("Force kill blocked — cannot kill protected process: '%s'", target)
        print(f"🛡️ Force kill blocked — protected process: '{target}'")
        return False

    # Check if app name matches an alias in _APP_MAP (e.g. 'vscode' -> 'code')
    match = _rank_match(target)
    if match and not match[0].endswith(":"):
        target = match[0]

    try:
        print(f"🛑 Force killing '{target}.exe'...")
        res = subprocess.run(
            ["taskkill", "/F", "/IM", f"{target}.exe", "/T"],
            creationflags=subprocess.CREATE_NO_WINDOW,
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            log.info("Force killed app: %s.exe", target)
            return True
        log.warning("taskkill for %s.exe returned %d: %s", target, res.returncode, res.stderr.strip())
        return False
    except Exception as e:  # noqa: BLE001
        log.error("Failed to force kill %s: %s", target, e)
        return False


# =============================================================
# APP LAUNCHER — with ranked matching
# =============================================================

# Module-level constant — built once at import time, never changes
# Entries with commands ending in ':' are protocol URIs (launched via os.startfile)
_APP_MAP = {
    # --- Dev Tools ---
    "code":                ("code", "VS Code"),
    "vscode":              ("code", "VS Code"),
    "vs code":             ("code", "VS Code"),
    "visual studio code":  ("code", "VS Code"),
    "terminal":            ("wt", "Windows Terminal"),
    "windows terminal":    ("wt", "Windows Terminal"),
    "cmd":                 ("cmd", "Command Prompt"),
    "command prompt":      ("cmd", "Command Prompt"),
    "powershell":          ("powershell", "PowerShell"),
    "notepad":             ("notepad", "Notepad"),
    # --- Browsers ---
    "chrome":              ("chrome", "Google Chrome"),
    "google chrome":       ("chrome", "Google Chrome"),
    "browser":             ("chrome", "Google Chrome"),
    "browse":              ("chrome", "Google Chrome"),
    "edge":                ("msedge", "Microsoft Edge"),
    "microsoft edge":      ("msedge", "Microsoft Edge"),
    # --- File System ---
    "explorer":            ("explorer", "File Explorer"),
    "file explorer":       ("explorer", "File Explorer"),
    "files":               ("explorer", "File Explorer"),
    # --- Utilities ---
    "calculator":          ("calc", "Calculator"),
    "calc":                ("calc", "Calculator"),
    "task manager":        ("taskmgr", "Task Manager"),
    "snipping tool":       ("snippingtool", "Snipping Tool"),
    "snip":                ("snippingtool", "Snipping Tool"),
    "paint":               ("mspaint", "Paint"),
    # --- Windows Settings (protocol URI) ---
    "settings":            ("ms-settings:", "Windows Settings"),
    "windows settings":    ("ms-settings:", "Windows Settings"),
    # --- Store / UWP Apps (protocol URIs) ---
    "whatsapp":            ("whatsapp:", "WhatsApp"),
    "telegram":            ("tg:", "Telegram"),
    "discord":             ("discord:", "Discord"),
    # --- Media ---
    "spotify":             ("spotify:", "Spotify"),
    "vlc":                 ("vlc", "VLC Media Player"),
}


def _rank_match(lookup):
    """Find the best matching app using ranked scoring.

    Scoring: exact match (3) > starts_with (2) > contains (1)
    When multiple keys have the same score, the first one in insertion order wins.
    Since _APP_MAP uses a regular dict (insertion-ordered since Python 3.7),
    this is deterministic — more specific entries should be listed first.

    Returns (cmd, display_name) or None.
    """
    best_score = 0
    best_match = None

    for key, value in _APP_MAP.items():
        if key == lookup:
            # Exact match — return immediately, can't do better
            return value
        elif key.startswith(lookup) and 2 > best_score:
            best_score = 2
            best_match = value
        elif lookup in key and 1 > best_score:
            best_score = 1
            best_match = value

    return best_match


def _resolve_app(cmd: str) -> str | None:
    """Resolve an application command or name to an executable path or protocol URI.

    Checks in order:
    1. Protocol URIs (ending in ':')
    2. shutil.which(cmd) (handles PATH, .exe, .cmd, .bat)
    3. Windows Registry App Paths (HKCU and HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths)
    4. Standard Windows system directories (System32, Windows, Program Files, Program Files (x86))
    """
    if cmd.endswith(":"):
        return cmd

    # 1. shutil.which checks PATH and PATHEXT (.com, .exe, .bat, .cmd)
    resolved = shutil.which(cmd)
    if resolved:
        return resolved

    # 2. Windows Registry App Paths (handles Google Chrome, MS Edge, etc.)
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for sub in (
            f"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\{cmd}",
            f"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\{cmd}.exe",
        ):
            try:
                with winreg.OpenKey(root, sub) as key:
                    val, _ = winreg.QueryValueEx(key, "")
                    if val and os.path.exists(val):
                        return val
            except OSError:
                pass

    # 3. Standard Windows system directories
    system_dirs = [
        os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "System32"),
        os.environ.get("WINDIR", "C:\\Windows"),
        os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files")),
        os.path.join(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")),
    ]
    for directory in system_dirs:
        if directory:
            candidate = os.path.join(directory, f"{cmd}.exe")
            if os.path.exists(candidate):
                return candidate

    return None


def _launch(cmd, display_name):
    """Launch a command, auto-detecting protocol URIs vs normal executables."""
    try:
        print(f"🚀 Launching {display_name}...")
        if cmd.endswith(":"):
            # Protocol URI (ms-settings:, whatsapp:, spotify:, etc.)
            os.startfile(cmd)
            log.info("Launched app via protocol: %s (cmd: %s)", display_name, cmd)
            return True, display_name

        resolved = _resolve_app(cmd)
        if resolved:
            subprocess.Popen([resolved])
            log.info("Launched app: %s (cmd: %s -> %s)", display_name, cmd, resolved)
            return True, display_name

        # Fallback to direct call / os.startfile in case Windows Shell knows it
        try:
            os.startfile(cmd)
            log.info("Launched app via shell fallback: %s (cmd: %s)", display_name, cmd)
            return True, display_name
        except OSError:
            pass

        log.error("Could not resolve executable for %s (cmd: %s)", display_name, cmd)
        return False, display_name
    except Exception as e:  # noqa: BLE001
        log.error("Failed to launch %s: %s", display_name, e)
        return False, display_name


def _search_start_apps(app_name: str) -> str | None:
    """Dynamically search Windows Start menu apps via PowerShell Get-StartApps."""
    try:
        safe_name = re.sub(r'[^a-zA-Z0-9\s._-]', '', app_name)
        if not safe_name:
            return None
        ps_cmd = f'Get-StartApps | Where-Object {{ $_.Name -match "{safe_name}" }} | Select-Object -First 1 AppID | ConvertTo-Json'
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            creationflags=flags,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout.strip())
            if isinstance(data, dict) and "AppID" in data:
                return str(data["AppID"])
            if isinstance(data, str) and data:
                return data
    except Exception as e:  # noqa: BLE001
        log.warning("PowerShell Get-StartApps search failed for '%s': %s", app_name, e)
    return None


def open_app(app_name):
    """Launch an application by name.

    Uses ranked matching: exact > starts_with > contains.
    Falls back to _resolve_app for unmapped application names.

    Returns:
        (success: bool, display_name: str)
    """
    lookup = app_name.lower().strip()

    # 1. Ranked match against the app map
    match = _rank_match(lookup)
    if match:
        cmd, display_name = match
        return _launch(cmd, display_name)

    # 2. Fallback — validate name, then check if it can be resolved before launching
    if not re.match(r'^[\w\s.\-]+$', app_name):
        log.warning("Invalid app name rejected: '%s'", app_name)
        return False, app_name

    resolved = _resolve_app(app_name)
    if not resolved:
        # Dynamic PowerShell Get-StartApps search fallback
        appid = _search_start_apps(app_name)
        if appid:
            try:
                print(f"🚀 Launching via StartApps: {app_name} ({appid})...")
                subprocess.Popen(f'explorer shell:AppsFolder\\{appid}', shell=True)
                log.info("Launched app via Get-StartApps: %s (AppID: %s)", app_name, appid)
                return True, app_name
            except Exception as e:  # noqa: BLE001
                log.error("Failed to launch StartApp '%s' with AppID '%s': %s", app_name, appid, e)
                return False, app_name

        print(f"❌ '{app_name}' not found on this system.")
        log.warning("App not found on system: '%s'", app_name)
        return False, app_name

    try:
        print(f"🚀 Trying to launch '{app_name}'...")
        if resolved.endswith(":"):
            os.startfile(resolved)
        else:
            subprocess.Popen([resolved])
        log.info("Launched via fallback: %s -> %s", app_name, resolved)
        return True, app_name
    except Exception as e:  # noqa: BLE001
        log.error("Could not launch app '%s': %s", app_name, e)
        return False, app_name
