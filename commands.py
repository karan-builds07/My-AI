"""Central Command Router — decorator-based plugin system.

Each command registers itself with @command() and declares its trigger words.
The process() function routes user input to the appropriate handler.
"""

import io
import re
import sys
from collections.abc import Callable
from typing import Any

# pyrefly: ignore [missing-import, untyped-import]
import pyperclip

import app_controls
import downloader
import media_controls
import screen_utils
import system_utils
from config import ASSISTANT_LABEL
from logger import log

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass

# =============================================================
# CONSTANTS — defined here so handlers below can reference them
# =============================================================

# Common misspellings of "download" — kept in sync with trigger_words in @command
_DOWNLOAD_KEYWORDS = {"download", "downlaod", "donwload", "downlod", "dowload", "dwnload"}

# =============================================================
# COMMAND REGISTRY
# =============================================================
_commands: list[dict[str, Any]] = []  # List of registered commands


def command(name: str, trigger_words: Any, keyword_phrases: list[str] | None = None):
    """Decorator to register a command handler.

    Args:
        name: Human-readable command name (for logging)
        trigger_words: Set of single words — if ANY appear in the input,
                       the keyword_phrases are checked.
        keyword_phrases: List of multi-word phrases to match in text_lower.
                         If None, trigger_words alone are sufficient.
    """
    def decorator(fn: Callable[..., Any]):
        _commands.append({
            "name": name,
            "trigger_words": set(trigger_words),
            "keyword_phrases": keyword_phrases,
            "handler": fn,
        })
        return fn
    return decorator


# Fast pre-filter — union of ALL trigger words across all commands
# Built lazily after all commands are registered
_all_trigger_words: set[str] | None = None


def _get_all_trigger_words() -> set[str]:
    global _all_trigger_words
    if _all_trigger_words is None:
        _all_trigger_words = set()
        for cmd in _commands:
            tw = cmd.get("trigger_words")
            if isinstance(tw, set):
                _all_trigger_words.update(tw)
    return _all_trigger_words


# =============================================================
# COMMAND HANDLERS
# =============================================================

# --- Screen Recording (not yet implemented) ---
@command(
    name="Screen Recording",
    trigger_words={"record", "recording"},
    keyword_phrases=["screen record", "screen recording", "start recording", "record screen", "record my screen"],
)
def _cmd_screen_record(text_lower, words, user_input):
    print("\u26a0\ufe0f Screen recording is not available yet.")
    return "Tell the user that screen recording is not available yet, but you're working on adding it."


# --- Live Call Mode Switch ---
@command(
    name="Live Call Switch",
    trigger_words={"live", "call", "voice"},
    keyword_phrases=["live call", "switch to call", "switch to live", "voice mode", "call mode", "talk to me"],
)
def _cmd_live_call(text_lower, words, user_input):
    print("\U0001f4de To switch to live call mode, exit this and run: python live_call.py")
    return "Tell the user: To switch to live voice call mode, they need to exit this text mode by typing 'exit', then run 'python live_call.py' in the terminal. Keep it brief."


# --- Screenshot Capture ---
@command(
    name="Screenshot",
    trigger_words={"screenshot", "screen", "capture", "snap"},
    keyword_phrases=["screenshot", "screen shot", "capture screen", "take a screenshot", "snap screen"],
)
def _cmd_screenshot(text_lower, words, user_input):
    print(f"⚡ {ASSISTANT_LABEL} Triggered: Capturing screen...")
    success, filename = screen_utils.take_screenshot()
    if success:
        print(f"✅ Screenshot saved as {filename}!")
        return f"Tell the user that you successfully took a screenshot and saved it as {filename}."
    else:
        print("❌ Screenshot failed.")
        return "Tell the user the screenshot capture failed."


# --- Lock Screen ---
@command(
    name="Lock Screen",
    trigger_words={"lock"},
    keyword_phrases=None,  # Custom matching logic below
)
def _cmd_lock_screen(text_lower, words, user_input):
    # Only fire when "lock" + system-related word
    if not any(kw in text_lower for kw in ["screen", "pc", "computer", "system", "laptop"]):
        return None  # Not a lock command

    # Intent gate: only fire on imperative commands, not questions about locking.
    # A question opener at the START of the sentence = not a command, even if it
    # contains phrases like "lock the screen". Without this anchor, asking
    # "Why didn't you lock the screen?" would actually lock the PC.
    is_question = bool(re.match(
        r'^(how|why|what|when|where|did you|didn\'t|wasn\'t|isn\'t|are you|am i|can you)',
        text_lower
    ))
    is_imperative = any(kw in text_lower for kw in [
        "lock my", "lock the", "lock this", "lock screen", "lock pc",
        "lock system", "lock laptop", "lock computer"
    ])
    if is_question and not is_imperative:
        return None  # Let the LLM handle it naturally
    if is_question and is_imperative:
        # e.g. "why didn't you lock the screen?" — contains imperative phrase
        # but the sentence is clearly interrogative, not a command
        return None

    # Check for a time delay: "after 10 seconds", "in 3 sec", etc.
    delay_match = re.search(
        r'(?:after|in)\s+(?:the\s+)?(?:next\s+)?(?:like\s+)?(\d+)\s*(seconds?|secs?|minutes?|mins?|m|s)\b',
        text_lower
    )
    delay_seconds = 0
    if delay_match:
        amount = int(delay_match.group(1))
        unit = delay_match.group(2)
        if unit.startswith("m") and unit != "ms":
            delay_seconds = amount * 60
        else:
            delay_seconds = amount

    print(f"⚡ {ASSISTANT_LABEL} Triggered: Locking system...")
    success = system_utils.lock_screen(delay=delay_seconds)
    if success:
        if delay_seconds > 0:
            return f"Tell the user that you've scheduled a screen lock in {delay_seconds} seconds."
        print("✅ Screen locked!")
        return "Tell the user that you just locked their screen securely."
    else:
        print("❌ Lock failed.")
        return "Tell the user the screen lock command failed."


# --- Volume Up ---
@command(
    name="Volume Up",
    trigger_words={"volume", "louder"},
    keyword_phrases=["volume up", "louder", "increase volume", "turn up the volume", "raise volume", "turn it up"],
)
def _cmd_volume_up(text_lower, words, user_input):
    media_controls.volume_up()
    return "Tell the user you just cranked the volume up."


# --- Volume Down ---
@command(
    name="Volume Down",
    trigger_words={"volume", "quieter"},
    keyword_phrases=["volume down", "lower volume", "decrease volume", "turn down the volume", "quieter", "reduce volume", "turn it down"],
)
def _cmd_volume_down(text_lower, words, user_input):
    media_controls.volume_down()
    return "Tell the user you just turned the volume down."


# --- Mute Toggle ---
@command(
    name="Mute Toggle",
    trigger_words={"mute", "unmute"},
    keyword_phrases=["mute", "unmute", "toggle mute"],
)
def _cmd_mute(text_lower, words, user_input):
    media_controls.mute_toggle()
    return "Tell the user you toggled mute on their system."


# --- Play/Pause ---
@command(
    name="Play/Pause",
    trigger_words={"play", "pause", "resume"},
    keyword_phrases=["play music", "pause music", "play song", "pause song", "resume music", "resume song", "play pause"],
)
def _cmd_play_pause(text_lower, words, user_input):
    media_controls.play_pause()
    return "Tell the user you toggled play/pause for their media."


# --- Next Track ---
@command(
    name="Next Track",
    trigger_words={"next", "skip"},
    keyword_phrases=["next song", "next track", "skip song", "skip track", "skip this"],
)
def _cmd_next_track(text_lower, words, user_input):
    media_controls.next_track()
    return "Tell the user you skipped to the next track."


# --- Previous Track ---
@command(
    name="Previous Track",
    trigger_words={"previous", "prev"},
    keyword_phrases=["previous song", "previous track", "last song", "go back song", "prev track"],
)
def _cmd_prev_track(text_lower, words, user_input):
    media_controls.prev_track()
    return "Tell the user you went back to the previous track."


# --- Switch Window ---
@command(
    name="Switch Window",
    trigger_words={"switch", "alt"},
    keyword_phrases=["switch window", "alt tab", "next window", "change window"],
)
def _cmd_switch_window(text_lower, words, user_input):
    app_controls.switch_window()
    return "Tell the user you switched to the next window."


# --- Close Window (with self-protection) ---
@command(
    name="Close Window",
    trigger_words={"close"},
    keyword_phrases=["close window", "close this", "close app", "alt f4", "close the window"],
)
def _cmd_close_window(text_lower, words, user_input):
    # Self-protection: check if we'd be closing our own terminal
    if app_controls.is_own_terminal_active():
        log.warning("Close window blocked — active window is our own terminal")
        return "Tell the user you can't close this window because it's the terminal you're running in. That would be like cutting the branch you're sitting on."
    closed = app_controls.close_window()
    if not closed:
        return f"Tell the user you can't close this window because it is protected (IDE, Python, or {ASSISTANT_LABEL})."
    return "Tell the user you closed the active window."


# --- Force Kill App ---
@command(
    name="Force Kill App",
    trigger_words={"kill", "force", "background"},
    keyword_phrases=None,
)
def _cmd_kill_app(text_lower, words, user_input):
    match = re.search(r'(?:kill|close|force close|hata do)\s+(.+?)(?:\s+from|\s+background|\s+se|$)', text_lower)
    app_name = None
    if match:
        app_name = match.group(1).strip()
        # Clean up filler prefixes/suffixes if present
        app_name = re.sub(r'^(?:(?:up|the|app|application)\s+)+', '', app_name).strip()
        app_name = re.sub(r'\s+(?:yaar|bro|please|for me|app|application)$', '', app_name).strip()
        if app_name in {"", "the", "app", "application", "it", "this", "window", "process"}:
            app_name = None

    if not app_name:
        # Fallback for Hinglish suffix e.g. "<app> ko background se hata do"
        hinglish_match = re.search(r'(.+?)(?:\s+ko)?\s+background\s+se\s+hata(?:\s+do|\s+de)?', text_lower)
        if hinglish_match:
            cand = hinglish_match.group(1).strip()
            cand = re.sub(r'^(?:please|bro|yaar|oye)\s+', '', cand).strip()
            cand = re.sub(r'^(?:(?:the|app|application)\s+)+', '', cand).strip()
            cand = re.sub(r'\s+(?:yaar|bro|please|for me|app|application)$', '', cand).strip()
            if cand and cand not in {"please", "bro", "yaar", "oye"}:
                app_name = cand

    if app_name:
        success = app_controls.force_kill_app(app_name)
        if success:
            return f"Tell the user you just force-killed {app_name} from running in the background."
        else:
            return f"Tell the user you couldn't terminate '{app_name}'. It might not be running or is protected from being closed."
    return None


# --- Open App ---
@command(
    name="Open App",
    trigger_words={"open", "launch", "start"},
    keyword_phrases=None,  # Custom matching logic
)
def _cmd_open_app(text_lower, words, user_input):
    # Must contain "open/launch/start" as a verb prefix
    if not any(text_lower.startswith(prefix) or f" {prefix}" in text_lower for prefix in ["open ", "launch ", "start "]):
        return None

    app_name = _extract_app_name(text_lower)
    if app_name:
        success, display_name = app_controls.open_app(app_name)
        if success:
            return f"Tell the user you just opened {display_name} for them."
        else:
            return f"Tell the user you couldn't find an app called '{display_name}'. Ask what they'd like to open instead."
    return None


# --- Clipboard Reading ---
@command(
    name="Clipboard",
    trigger_words={"clipboard", "copied"},
    keyword_phrases=["clipboard", "copied"],
)
def _cmd_clipboard(text_lower, words, user_input):
    try:
        clipboard_content = pyperclip.paste().strip()
    except Exception as e:  # noqa: BLE001
        log.warning("Failed to read clipboard: %s", e)
        clipboard_content = ""

    if clipboard_content:
        # If it's a URL and user also said "download", trigger the downloader
        if clipboard_content.startswith(("http://", "https://")) and words & _DOWNLOAD_KEYWORDS:
            return _handle_download(clipboard_content, text_lower, source="clipboard")
        else:
            print(f"📋 (Reading from Clipboard: {clipboard_content[:30]}...)")
            return f"{user_input}\n\n[Here is the text I just copied to my clipboard: {clipboard_content}]"
    else:
        print("📋 (Clipboard is empty!)")
        return "Tell the user their clipboard is currently empty."


# --- Download (standalone) ---
@command(
    name="Download",
    trigger_words={"download", "downlaod", "donwload", "downlod", "dowload", "dwnload"},
    keyword_phrases=None,  # Trigger words alone are sufficient — router already verified a word matched
)
def _cmd_download(text_lower, words, user_input):
    # 1. Check for a direct URL in the user's input
    url_match = re.search(r'https?://\S+', user_input)
    if url_match:
        url = url_match.group(0).rstrip('.,!?)"\']')
        return _handle_download(url, text_lower, source="input")

    # 2. Fall back to clipboard URL
    try:
        clipboard_content = pyperclip.paste().strip()
    except Exception as e:  # noqa: BLE001
        log.warning("Failed to read clipboard: %s", e)
        clipboard_content = ""

    if clipboard_content.startswith(("http://", "https://")):
        return _handle_download(clipboard_content, text_lower, source="clipboard")
    return None


# =============================================================
# SHARED HELPERS
# =============================================================


def _extract_app_name(text_lower):
    """Extract app name from 'open X' or 'launch X' commands, stripping filler words."""
    match = re.search(r'(?:open|launch|start|run)\s+(.+?)(?:\s+please|\s+for me|\s+bro|\s+yaar|$)', text_lower)
    if match:
        name = match.group(1).strip()
        # Strip common filler prefixes like 'up', 'the', 'app', 'application' (e.g. 'open up spotify', 'open the chrome')
        name = re.sub(r'^(?:(?:up|the|app|application)\s+)+', '', name).strip()
        if name in {"", "up", "the", "app", "application"}:
            return None
        return name
    return None


def _extract_kill_app_name(text_lower: str) -> str | None:
    """Extract app name from kill/force-close commands (English & Hinglish)."""
    # 1. Hinglish suffix: "<app> (ko)? background se hata (do|de)?"
    hinglish_match = re.search(
        r'(.+?)(?:\s+ko)?\s+background\s+se\s+hata(?:\s+do|\s+de)?(?:\s+yaar|\s+please|\s+bro|$)',
        text_lower,
    )
    if hinglish_match:
        cand = hinglish_match.group(1).strip()
        cand = re.sub(r'^(?:please|bro|yaar|oye)\s+', '', cand).strip()
        cand = re.sub(r'^(?:(?:the|app|application)\s+)+', '', cand).strip()
        cand = re.sub(r'\s+(?:app|application)$', '', cand).strip()
        if cand and cand not in {"please", "bro", "yaar", "oye"}:
            return cand

    # 2. Hinglish prefix: "background se hata (do|de)? <app>"
    hinglish_prefix_match = re.search(
        r'background\s+se\s+hata(?:\s+do|\s+de)?\s+(.+?)(?:\s+please|\s+bro|\s+yaar|$)',
        text_lower,
    )
    if hinglish_prefix_match:
        cand = hinglish_prefix_match.group(1).strip()
        cand = re.sub(r'^(?:(?:the|app|application)\s+)+', '', cand).strip()
        cand = re.sub(r'\s+(?:app|application)$', '', cand).strip()
        if cand:
            return cand

    # 3. English: "(?:force\s+close|kill)\s+<app>"
    match = re.search(
        r'(?:force\s+close|kill)\s+(.+?)(?:\s+please|\s+for me|\s+bro|\s+yaar|$)',
        text_lower,
    )
    if match:
        name = match.group(1).strip()
        name = re.sub(r'^(?:(?:up|the|app|application)\s+)+', '', name).strip()
        name = re.sub(r'\s+(?:app|application)$', '', name).strip()
        if name in {"", "the", "app", "application", "it", "this", "window", "process"}:
            return None
        return name

    return None


def _handle_download(url, text_lower, source="clipboard"):
    """Unified download handler — used by both clipboard and standalone download commands."""
    if source == "clipboard":
        print("🔗 URL detected on Clipboard!")
    else:
        print(f"🔗 URL detected in input: {url}")
    print("⚡ Triggering Downloader...")
    is_audio_only = any(kw in text_lower for kw in ["audio", "song", "mp3"])
    status = downloader.download(url, audio_only=is_audio_only)
    if status == "FINISHED":
        return "Tell the user the media download finished successfully and is now saved in their Downloads folder."
    elif status == "STARTED_BG":
        return "Tell the user you've kicked off the download in the background — it'll land in their Downloads folder once it's done. They can keep chatting while it runs."
    elif status == "DUPLICATE":
        return "Tell the user this URL is already being downloaded, they don't need to ask again."
    else:
        return "Tell the user that the download failed. They should check the URL and their internet connection."


# =============================================================
# MAIN ROUTER
# =============================================================
def process(user_input: str) -> str:
    """Central command router — checks user input against ALL registered commands.

    Used by both main.py (text mode) and live_call.py (voice mode).

    Returns:
        Modified user_input string to send to brain.think().
        - If a command was executed: replaced with an instruction for the AI
        - If no command matched: returns original user_input unchanged
    """
    text_lower = user_input.lower()
    words = set(re.findall(r'\b\w+\b', text_lower))

    # Fast exit: if no trigger word from ANY command appears, skip all checks
    if not words & _get_all_trigger_words():
        return user_input

    # Try each registered command
    for cmd in _commands:
        trigger_words = cmd.get("trigger_words")
        if not isinstance(trigger_words, set):
            continue

        # Check if any trigger word matches
        if not (words & trigger_words):
            continue

        # Check keyword phrases (if specified)
        phrases = cmd.get("keyword_phrases")
        if phrases is not None and not any(kw in text_lower for kw in phrases):
            continue

        # Run the handler
        handler = cmd.get("handler")
        if callable(handler):
            result = handler(text_lower, words, user_input)
            if result is not None:
                log.info("Command fired: %s", cmd.get("name", "unknown"))
                return str(result)

    return user_input
