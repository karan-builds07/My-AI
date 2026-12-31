r"""My AI — User Settings Manager.

Provides a simple JSON-backed settings store in %APPDATA%\Antigravity\settings.json
so non-technical users can configure the assistant without editing .env files.

Public API
----------
    load_settings() -> dict
    save_settings(settings: dict) -> None
    get(key: str, default=None) -> any
    set(key: str, value) -> None

Default settings are merged with any stored settings, so new keys added in
future versions are automatically available without breaking existing installs.
"""

import json
import logging
import os
from typing import Any

log = logging.getLogger(__name__)

_APP_NAME = "Antigravity"
_SETTINGS_DIR = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), _APP_NAME
)
_SETTINGS_PATH = os.path.join(_SETTINGS_DIR, "settings.json")

# Default settings — shipped with the app, overridden by user's stored settings
_DEFAULTS: dict[str, Any] = {
    "user_name": "User",
    "assistant_name": "",
    "voice_en": "en-IN-PrabhatNeural",
    "voice_hi": "hi-IN-MadhurNeural",
    "primary_model": "llama-3.3-70b-versatile",
    "fallback_model": "llama-3.1-8b-instant",
    "whisper_model": "whisper-large-v3-turbo",
    "rvc_model_name": "",
    "theme": "dark",
    "version": "1.2.0",
}

_cache: dict[str, Any] | None = None


def load_settings() -> dict[str, Any]:
    """Load settings from disk, merging with defaults.

    Returns:
        A dict with all settings. Missing keys fall back to defaults.
    """
    global _cache
    settings = dict(_DEFAULTS)
    if os.path.exists(_SETTINGS_PATH):
        try:
            with open(_SETTINGS_PATH, encoding="utf-8") as fh:
                stored = json.load(fh)
            if isinstance(stored, dict):
                settings.update(stored)
        except Exception as _e:  # noqa: BLE001
            log.debug("Settings file corrupt or unreadable, using defaults: %s", _e)
    _cache = settings
    return settings


def save_settings(settings: dict[str, Any]) -> None:
    """Persist settings to disk.

    Args:
        settings: The full settings dict to save.
    """
    global _cache
    os.makedirs(_SETTINGS_DIR, exist_ok=True)
    with open(_SETTINGS_PATH, "w", encoding="utf-8") as fh:
        json.dump(settings, fh, indent=2, ensure_ascii=False)
    _cache = settings


def get(key: str, default: Any = None) -> Any:
    """Read a single setting value.

    Args:
        key:     The setting key (e.g. 'user_name').
        default: Fallback if the key is missing.

    Returns:
        The setting value or default.
    """
    if _cache is None:
        load_settings()
    return _cache.get(key, _DEFAULTS.get(key, default))  # type: ignore[union-attr]


def set(key: str, value: Any) -> None:
    """Update a single setting and persist to disk.

    Args:
        key:   The setting key.
        value: The new value.
    """
    if _cache is None:
        load_settings()
    _cache[key] = value  # type: ignore[index]
    save_settings(_cache)  # type: ignore[arg-type]


def reset_to_defaults() -> None:
    """Reset all settings to factory defaults and persist."""
    save_settings(dict(_DEFAULTS))


if __name__ == "__main__":
    # Interactive settings viewer / editor
    settings = load_settings()
    print("\n=== My AI Settings ===")
    for k, v in settings.items():
        print(f"  {k}: {v!r}")
    print(f"\nSettings file: {_SETTINGS_PATH}")
