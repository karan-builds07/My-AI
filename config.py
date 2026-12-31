"""My AI — Application Configuration.

Single source of truth for all environment variables, API clients,
identity constants, and directory paths.

Priority for API key resolution:
    1. GROQ_API_KEY environment variable / .env file  (dev workflow)
    2. DPAPI encrypted credential store               (production install)
    3. GUI onboarding wizard prompts the user         (first run — no console prompt)
"""

import os

from groq import Groq, GroqError

from logger import log

# ---------------------------------------------------------------------------
# Application Version — single source of truth (mirrors installer.iss / AppxManifest)
# ---------------------------------------------------------------------------
APP_VERSION = "1.2.0"

# ---------------------------------------------------------------------------
# Step 1: Load .env file (development fallback — checked before DPAPI)
# Searches: ./.env, ../config/.env, ./config/.env, ../.env
# ---------------------------------------------------------------------------
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
_candidate_envs = [
    os.path.join(_this_dir, ".env"),
    os.path.join(_parent_dir, "config", ".env"),
    os.path.join(_this_dir, "config", ".env"),
    os.path.join(_parent_dir, ".env"),
]
_env_path = next((p for p in _candidate_envs if os.path.exists(p)), _candidate_envs[0])
if os.path.exists(_env_path):
    with open(_env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                # Strip surrounding quotes from values (handles KEY="value" format)
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key.strip(), value)

# ---------------------------------------------------------------------------
# Step 2: Resolve the API key — priority order:
#   1. Environment variable / .env  (dev workflow)
#   2. DPAPI secure credential store (production install)
#   3. GUI onboarding wizard will handle missing key at UI startup
#      (no raw console prompt in production — the GUI calls save_api_key directly)
# ---------------------------------------------------------------------------
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or "").strip()

if not GROQ_API_KEY:
    # Try the DPAPI-encrypted credential store
    try:
        from credential_store import load_api_key

        GROQ_API_KEY = load_api_key() or ""
        if GROQ_API_KEY:
            log.info("API key loaded from DPAPI credential store")
        else:
            # In GUI mode the onboarding wizard will provide the key before
            # any AI call is made. We allow startup without a key here and
            # let config.groq_client be re-initialized after onboarding.
            log.info(
                "No API key found — GUI onboarding wizard will collect it on first run"
            )
    except (ImportError, OSError, AttributeError, RuntimeError) as _cred_err:
        log.warning("Credential store unavailable at startup: %s", _cred_err)

# Basic validation — Groq keys start with "gsk_" and are 50+ characters
if GROQ_API_KEY and (not GROQ_API_KEY.startswith("gsk_") or len(GROQ_API_KEY) < 50):
    log.warning("GROQ_API_KEY looks malformed (expected 'gsk_...' with 50+ chars).")

# Shared Groq client — reused by brain, ears, and live_call.
# Will be None if no key is available yet (GUI onboarding fills this in).
groq_client: Groq | None = None
if GROQ_API_KEY:
    try:
        groq_client = Groq(api_key=GROQ_API_KEY)
        log.info("Groq client initialized successfully")
    except (GroqError, ValueError, TypeError, OSError) as _groq_err:
        log.error("Failed to initialize Groq client: %s", _groq_err)


def reinitialize_groq_client(api_key: str) -> None:
    """Re-initialize the shared Groq client after GUI onboarding supplies the key.

    Call this from the onboarding wizard after the user submits a valid key.
    """
    global GROQ_API_KEY, groq_client
    cleaned = api_key.strip()
    if not cleaned:
        raise ValueError("API key cannot be empty")
    GROQ_API_KEY = cleaned
    groq_client = Groq(api_key=GROQ_API_KEY)
    log.info("Groq client re-initialized after onboarding")


def _cfg(env_key: str, setting_key: str, default: str) -> str:
    """Resolve a string setting: env/.env -> settings.json -> built-in default."""
    env_val = os.environ.get(env_key)
    if env_val is not None:
        return env_val
    try:
        import settings as _settings

        stored = _settings.get(setting_key, "")
        if isinstance(stored, str) and stored.strip():
            return stored.strip()
    except (ImportError, OSError, ValueError, TypeError):
        pass
    return default


# -------------------------------------------------------------
# Centralized Identity & Persona Configuration
# -------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Active User Identity
USER_NAME = _cfg("USER_NAME", "user_name", "User")

# Active Assistant Identity (None = unconfigured; product name is My AI)
_raw_assistant_name = _cfg("ASSISTANT_NAME", "assistant_name", "").strip()
ASSISTANT_NAME: str | None = _raw_assistant_name if _raw_assistant_name else None
IS_NAME_CONFIGURED: bool = ASSISTANT_NAME is not None

# Generic Display Label (used for UI response labeling when no custom name is set)
ASSISTANT_LABEL: str = ASSISTANT_NAME if ASSISTANT_NAME else "My AI"

# Optional Persona Customization (provided by profile system, None by default)
_raw_title = (os.environ.get("ASSISTANT_TITLE") or "").strip()
ASSISTANT_TITLE: str | None = _raw_title if _raw_title else None

_raw_lore = (os.environ.get("ASSISTANT_LORE") or "").strip()
ASSISTANT_LORE: str | None = _raw_lore if _raw_lore else None

_raw_wake = (os.environ.get("WAKE_PHRASE") or "").strip()
WAKE_PHRASE: str | None = _raw_wake if _raw_wake else None

# HTTP User-Agent String
USER_AGENT_STRING: str = f"MyAIAssistant/{APP_VERSION}"

# Models
PRIMARY_MODEL = _cfg("PRIMARY_MODEL", "primary_model", "llama-3.3-70b-versatile")
FALLBACK_MODEL = _cfg("FALLBACK_MODEL", "fallback_model", "llama-3.1-8b-instant")
WHISPER_MODEL = _cfg("WHISPER_MODEL", "whisper_model", "whisper-large-v3-turbo")

# Voice & Audio — high-quality Edge-TTS voices (no local neural models required)
VOICE_EN = _cfg("VOICE_EN", "voice_en", "en-IN-PrabhatNeural")
VOICE_HI = _cfg("VOICE_HI", "voice_hi", "hi-IN-MadhurNeural")
CUDA_DEVICE = os.environ.get("CUDA_DEVICE", "cuda:0")

# Standard System Directories
SCREENSHOTS_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "Screenshots")
DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "MyAI")

# ---------------------------------------------------------------------------
# RVC Voice Cloning — DISABLED in production builds by default.
# No model assets are bundled with the distribution.
# CUDA_DEVICE and is_cuda_available() remain exported for mouth.py compatibility.
# ---------------------------------------------------------------------------
RVC_MODEL_NAME: str = ""
RVC_MODEL_PATH: str = ""
RVC_INDEX_PATH: str = ""


def is_cuda_available() -> bool:
    """Safely check if PyTorch with CUDA support is functional."""
    try:
        import torch

        return torch.cuda.is_available()
    except (ImportError, RuntimeError):
        return False
