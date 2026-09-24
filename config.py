import os

from groq import Groq

from logger import log

# ---------------------------------------------------------------------------
# Application Version — single source of truth (mirrors installer.iss)
# ---------------------------------------------------------------------------
APP_VERSION = "1.1.0"

# ---------------------------------------------------------------------------
# Step 1: Load .env file (development fallback — checked before DPAPI)
# Searches: ./. env, ../config/.env, ./config/.env, ../.env
# ---------------------------------------------------------------------------
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
_candidate_envs = [
    os.path.join(_this_dir, '.env'),
    os.path.join(_parent_dir, 'config', '.env'),
    os.path.join(_this_dir, 'config', '.env'),
    os.path.join(_parent_dir, '.env'),
]
_env_path = next((p for p in _candidate_envs if os.path.exists(p)), _candidate_envs[0])
if os.path.exists(_env_path):
    with open(_env_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                # Strip surrounding quotes from values (handles KEY="value" format)
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key.strip(), value)

# ---------------------------------------------------------------------------
# Step 2: Resolve the API key — priority order:
#   1. Environment variable / .env  (dev workflow)
#   2. DPAPI secure credential store (production install)
#   3. Interactive first-run prompt  → save to DPAPI (new install)
# ---------------------------------------------------------------------------
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or "").strip()

if not GROQ_API_KEY:
    # Try the DPAPI-encrypted credential store
    try:
        from credential_store import load_api_key, prompt_for_api_key, save_api_key
        GROQ_API_KEY = load_api_key() or ""
        if not GROQ_API_KEY:
            # First-run: interactively ask the user for the key
            log.info("No API key found in environment or credential store — starting first-run setup")
            GROQ_API_KEY = prompt_for_api_key()
            save_api_key(GROQ_API_KEY)
            log.info("API key saved to DPAPI credential store")
            print("  Setup complete! Starting My AI...\n")
    except Exception as _cred_err:
        log.error("Credential store error: %s", _cred_err)
        # If DPAPI itself fails (very rare — e.g. corrupted Windows profile),
        # raise a clear, actionable error instead of a bare RuntimeError.
        raise RuntimeError(
            "GROQ_API_KEY not found and secure credential storage failed.\n"
            "  Options:\n"
            "    1. Set GROQ_API_KEY=gsk_... in a .env file in the project root.\n"
            "    2. Delete the corrupted credential file and restart:\n"
            f"       %APPDATA%\\Antigravity\\credentials.bin\n"
            f"  Underlying error: {_cred_err}"
        ) from _cred_err

# Basic validation — Groq keys start with "gsk_" and are 50+ characters
if not GROQ_API_KEY.startswith("gsk_") or len(GROQ_API_KEY) < 50:
    log.warning("GROQ_API_KEY looks malformed (expected 'gsk_...' with 50+ chars).")

# Shared Groq client — reused by brain, ears, and live_call
groq_client = Groq(api_key=GROQ_API_KEY)
log.info("Groq client initialized successfully")

# -------------------------------------------------------------
# Centralized Identity & Persona Configuration
# -------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Active User Identity
USER_NAME = os.environ.get("USER_NAME", "Karan")

# Active Assistant Identity (None = not configured; no character name is hardcoded by default)
_raw_assistant_name = (os.environ.get("ASSISTANT_NAME") or "").strip()
ASSISTANT_NAME: str | None = _raw_assistant_name if _raw_assistant_name else None
IS_NAME_CONFIGURED: bool = ASSISTANT_NAME is not None

# Generic Display Label (used for console/UI response labeling when no name is configured)
ASSISTANT_LABEL: str = ASSISTANT_NAME if ASSISTANT_NAME else "My AI"

# Optional Persona Customization (Provided by future profile system, None by default)
_raw_title = (os.environ.get("ASSISTANT_TITLE") or "").strip()
ASSISTANT_TITLE: str | None = _raw_title if _raw_title else None

_raw_lore = (os.environ.get("ASSISTANT_LORE") or "").strip()
ASSISTANT_LORE: str | None = _raw_lore if _raw_lore else None

_raw_wake = (os.environ.get("WAKE_PHRASE") or "").strip()
WAKE_PHRASE: str | None = _raw_wake if _raw_wake else None

# HTTP User-Agent String
USER_AGENT_STRING: str = (
    f"{ASSISTANT_NAME}Assistant/1.0" if ASSISTANT_NAME else "AntigravityAssistant/1.0"
)

# Models
PRIMARY_MODEL = os.environ.get("PRIMARY_MODEL", "openai/gpt-oss-120b")
FALLBACK_MODEL = os.environ.get("FALLBACK_MODEL", "llama-3.1-8b-instant")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "whisper-large-v3-turbo")

# Voice & Audio
VOICE_EN = os.environ.get("VOICE_EN", "en-IN-PrabhatNeural")
VOICE_HI = os.environ.get("VOICE_HI", "hi-IN-MadhurNeural")
CUDA_DEVICE = os.environ.get("CUDA_DEVICE", "cuda:0")

# Standard System Directories
SCREENSHOTS_DIR = os.path.join(os.path.expanduser("~"), "Pictures", "Screenshots")
DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")
_candidate_models = [
    os.path.join(_parent_dir, "models"),
    os.path.join(BASE_DIR, "models"),
]
MODELS_DIR = next((p for p in _candidate_models if os.path.exists(p)), _candidate_models[1])

# Voice & Audio Models (Assets are decoupled file paths)
# RVC_MODEL_NAME: Set to the filename stem of your .pth/.index files (without extension).
# Leave unset (or set to "") to disable RVC voice conversion.
RVC_MODEL_NAME = os.environ.get("RVC_MODEL_NAME", "").strip()
RVC_MODEL_PATH = (
    os.path.join(MODELS_DIR, f"{RVC_MODEL_NAME}.pth")
    if RVC_MODEL_NAME and os.path.exists(os.path.join(MODELS_DIR, f"{RVC_MODEL_NAME}.pth"))
    else os.path.join(BASE_DIR, f"{RVC_MODEL_NAME}.pth") if RVC_MODEL_NAME else ""
)
RVC_INDEX_PATH = (
    os.path.join(MODELS_DIR, f"{RVC_MODEL_NAME}.index")
    if RVC_MODEL_NAME and os.path.exists(os.path.join(MODELS_DIR, f"{RVC_MODEL_NAME}.index"))
    else os.path.join(BASE_DIR, f"{RVC_MODEL_NAME}.index") if RVC_MODEL_NAME else ""
)


def is_cuda_available() -> bool:
    """Safely check if PyTorch with CUDA support is functional."""
    try:
        import torch
        return torch.cuda.is_available()
    except (ImportError, RuntimeError):
        return False
