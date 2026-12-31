"""System Tools and Function Calling definitions for Antigravity Assistant.

Provides structured tool specifications (compatible with Groq / OpenAI function calling)
and a unified execution dispatcher that routes tool calls to underlying OS automation modules.
"""

from typing import Any

# pyrefly: ignore [missing-import, untyped-import]
import pyperclip

import app_controls
import downloader
import media_controls
import screen_utils
import system_utils
from logger import log

# =============================================================
# TOOL SPECIFICATIONS (Groq / OpenAI JSON Schema)
# =============================================================
TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "take_screenshot",
            "description": "Capture a screenshot of the user's current desktop screen and save it to Pictures/Screenshots.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lock_screen",
            "description": "Lock the Windows workstation immediately or after an optional delay in seconds.",
            "parameters": {
                "type": "object",
                "properties": {
                    "delay_seconds": {
                        "type": "integer",
                        "description": "Number of seconds to wait before locking. Default 0 locks immediately.",
                        "default": 0,
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "control_media",
            "description": "Control system media playback: adjust volume, mute, play/pause, next track, or previous track.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "volume_up",
                            "volume_down",
                            "mute_toggle",
                            "play_pause",
                            "next_track",
                            "prev_track",
                        ],
                        "description": "The media action to perform.",
                    },
                    "steps": {
                        "type": "integer",
                        "description": "Steps for volume adjustments (each step is ~2%). Defaults to 5.",
                        "default": 5,
                    },
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_application",
            "description": "Launch or focus an application on the Windows PC by name (e.g. Chrome, VS Code, Spotify, Terminal, Notepad).",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Name of the application to open.",
                    }
                },
                "required": ["app_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "close_active_window",
            "description": "Close the currently active foreground window using Alt+F4 (protected from closing the assistant's own terminal).",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "switch_window",
            "description": "Switch to the next active window using Alt+Tab.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "download_media",
            "description": "Download video or audio from a given web URL (YouTube, etc.) in the background to the Downloads folder.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The HTTP/HTTPS URL of the video or audio to download.",
                    },
                    "audio_only": {
                        "type": "boolean",
                        "description": "True to extract audio as MP3; False to download best MP4 video.",
                        "default": False,
                    },
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_clipboard",
            "description": "Read the current text content from the Windows system clipboard.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


# =============================================================
# TOOL EXECUTION DISPATCHER
# =============================================================
def execute_tool(name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
    """Execute a tool by name with arguments and return (success, message).

    Args:
        name: Name of the tool matching TOOL_DEFINITIONS.
        arguments: Dictionary of arguments passed by the model.

    Returns:
        (success: bool, output_message: str)
    """
    log.info("Executing tool '%s' with args: %s", name, arguments)

    try:
        if name == "take_screenshot":
            success, filename = screen_utils.take_screenshot()
            if success:
                return True, f"Screenshot successfully taken and saved as '{filename}'."
            return False, f"Screenshot capture failed: {filename}"

        elif name == "lock_screen":
            delay = int(arguments.get("delay_seconds", 0))
            success = system_utils.lock_screen(delay=delay)
            if success:
                if delay > 0:
                    return (
                        True,
                        f"Workstation screen lock scheduled in {delay} seconds.",
                    )
                return True, "Workstation locked successfully."
            return False, "Failed to lock workstation screen."

        elif name == "control_media":
            action = arguments.get("action", "")
            steps = int(arguments.get("steps", 5))
            if action == "volume_up":
                res = media_controls.volume_up(steps=steps)
                return res, f"Volume increased by {steps} steps."
            elif action == "volume_down":
                res = media_controls.volume_down(steps=steps)
                return res, f"Volume decreased by {steps} steps."
            elif action == "mute_toggle":
                res = media_controls.mute_toggle()
                return res, "Mute toggled."
            elif action == "play_pause":
                res = media_controls.play_pause()
                return res, "Media play/pause toggled."
            elif action == "next_track":
                res = media_controls.next_track()
                return res, "Skipped to next track."
            elif action == "prev_track":
                res = media_controls.prev_track()
                return res, "Went back to previous track."
            return False, f"Unknown media action '{action}'."

        elif name == "open_application":
            app_name = arguments.get("app_name", "").strip()
            if not app_name:
                return False, "No application name provided."
            success, display_name = app_controls.open_app(app_name)
            if success:
                return True, f"Opened {display_name} successfully."
            return False, f"Could not find or launch application '{app_name}'."

        elif name == "close_active_window":
            if app_controls.is_own_terminal_active():
                return (
                    False,
                    "Blocked: Foreground window is the terminal running this assistant.",
                )
            res = app_controls.close_window()
            return res, "Closed active window." if res else "Failed to close window."

        elif name == "switch_window":
            res = app_controls.switch_window()
            return (
                res,
                "Switched to next window." if res else "Failed to switch window.",
            )

        elif name == "download_media":
            url = arguments.get("url", "").strip()
            audio_only = bool(arguments.get("audio_only", False))
            if not url:
                return False, "No URL provided for download."
            status = downloader.download(url, audio_only=audio_only)
            if status == "FINISHED":
                return (
                    True,
                    "Download finished successfully and saved to Downloads folder.",
                )
            elif status == "STARTED_BG":
                return (
                    True,
                    "Download started in background and will save to Downloads folder.",
                )
            elif status == "DUPLICATE":
                return True, "URL is already downloading in background."
            return False, "Download failed or URL is invalid."

        elif name == "read_clipboard":
            content = pyperclip.paste().strip()
            if content:
                preview = content[:200] + ("..." if len(content) > 200 else "")
                return True, f"Clipboard content: {preview}"
            return True, "Clipboard is currently empty."

        else:
            return False, f"Unknown tool: '{name}'"

    except Exception as e:  # noqa: BLE001
        log.error("Tool execution exception in '%s': %s", name, e, exc_info=True)
        return False, f"Tool execution failed with error: {e}"
