<div align="center">

# My AI

### Local-Control Windows Desktop AI Assistant

**Text & Voice | Two-Layer Command Routing | Windows Automation | DPAPI-Encrypted Keys**

[![Version](https://img.shields.io/badge/version-1.2.0-blue?style=flat-square)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.10-green?style=flat-square)](https://python.org)
[![Tests](https://img.shields.io/badge/tests-57%20passed-brightgreen?style=flat-square)](tests/)
[![License](https://img.shields.io/badge/license-MIT-orange?style=flat-square)](LICENSE.txt)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-blue?style=flat-square)](https://www.microsoft.com/windows)
[![GitHub](https://img.shields.io/badge/GitHub-karan--builds07%2FMy--AI-black?style=flat-square&logo=github)](https://github.com/karan-builds07/My-AI)

</div>

---

## 1. Project Overview

**My AI** (internal project name: **Project Antigravity**) is a Windows desktop assistant that pairs **local OS automation** with **cloud AI inference**. Unlike browser-only chatbots, it runs directly on Windows so it can open and close apps, capture screenshots, lock your screen, control media keys, read clipboard text, and download media from allowlisted domains.

> **Important:** My AI is a **local-control assistant powered by cloud AI services**, not a fully offline assistant. An internet connection and a Groq API key are required for LLM responses and speech-to-text, and Microsoft Edge-TTS is used for speech synthesis.

---

## 2. Key Features

| Feature | Implementation |
|---|---|
| **Text Mode** | Streaming interactive CLI (`main.py`) with persistent conversation memory |
| **Voice Mode** | Hands-free microphone capture, Groq Whisper STT, streamed sentence-by-sentence Edge-TTS playback, and acoustic echo settling (`live_call.py`, `ears.py`, `mouth.py`) |
| **System Tray Launcher** | Quick-launch tray icon for Text Mode and Voice Mode (`tray.py`) |
| **Two-Layer Command Routing** | Layer 1 deterministic regex/keyword router (`commands.py`) before Layer 2 LLM function calling (`brain.py`, `tools.py`) |
| **App & Window Control** | Launch apps (alias map, PATH, Registry App Paths, system dirs, `Get-StartApps`), switch windows (`Alt+Tab`), protected `Alt+F4` close, and protected `taskkill` force-close (`app_controls.py`) |
| **Media & System Controls** | Volume up/down, mute toggle, play/pause, next/previous track (`media_controls.py`); immediate or delayed workstation lock (`system_utils.py`) |
| **Screenshots & Clipboard** | Save screenshots to `~/Pictures/Screenshots/` (`screen_utils.py`); read clipboard text and detect downloadable URLs (`commands.py`, `tools.py`) |
| **Media Downloader** | Background `yt-dlp` downloader (MP4 or MP3) with a 2 GB cap, `noplaylist=True`, duplicate protection, and a trusted domain allowlist (`downloader.py`) |
| **World Context** | Non-blocking background-cached time, weather (`wttr.in`), and location (Windows Geolocation via `winsdk` + Nominatim, fallback `ipapi.co`) |
| **Multilingual Support** | English, Devanagari Hindi, and Romanized Punjabi/Hinglish prompts, Hinglish kill commands, and automatic Hindi/English Edge-TTS voice switching |
| **Encrypted Credentials** | Groq API key encrypted with Windows DPAPI in `%APPDATA%\Antigravity\credentials.bin` (`credential_store.py`) |

---

## 3. Architecture

My AI preserves a strict two-layer command execution model with **no arbitrary shell-execution tool exposed to the LLM**:

```text
User Input (Text via main.py  |  Voice via live_call.py + ears.py)
        │
        ▼
┌────────────────────────────────────┐
│ Layer 1: commands.py               │  Deterministic regex / trigger-word router
│ Runs locally with no LLM call      │  Handles common OS commands directly
└──────────────┬─────────────────────┘
               │ Returns command status prompt OR original input
               ▼
┌────────────────────────────────────┐
│ Layer 2: brain.py + tools.py       │  Groq LLM (llama-3.3-70b-versatile)
│ Streaming + typed tool schemas     │  Automatic HTTP 429 fallback
│ (8 explicit tools, no raw shell)   │  (llama-3.1-8b-instant)
└──────────────┬─────────────────────┘
               │
               ├──▶ Windows Automation Modules
               │    app_controls.py | media_controls.py | screen_utils.py
               │    system_utils.py | downloader.py
               │
               └──▶ Voice Mode Only: mouth.speak_stream()
                    Sentence chunks → Edge-TTS queue → pygame playback
```

---

## 4. Technology Stack

| Layer | Libraries / Services |
|---|---|
| Runtime | Python 3.10.x (Windows 10/11, 64-bit) |
| LLM & STT | `groq` (`llama-3.3-70b-versatile`, fallback `llama-3.1-8b-instant`, `whisper-large-v3-turbo`) |
| Speech I/O | `SpeechRecognition`, `PyAudio`, `edge-tts`, `pygame` |
| OS Automation | Win32 APIs via `ctypes`, `winreg`, `subprocess`, `pyautogui`, `pyperclip` |
| Media & Web | `yt-dlp`, `requests`, `winsdk` (Windows Geolocation) |
| Tray & Packaging | `pystray`, `Pillow`, Inno Setup 6 (`installer.iss`) |
| Quality & CI | `pytest`, `ruff`, GitHub Actions (`.github/workflows/ci.yml`) |
| Optional / Experimental | `rvc-python` + CUDA PyTorch (disabled by default in production) |

---

## 5. Installation

### Option A — Run from Source (Recommended for Developers)

**Prerequisites:**
- Windows 10 or 11 (64-bit)
- Python 3.10.x
- Free [Groq API key](https://console.groq.com/keys)
- Microphone (for Voice Mode only)
- FFmpeg in `PATH` (optional — needed by `yt-dlp` for MP3 extraction / MP4 merging)

```powershell
git clone https://github.com/karan-builds07/My-AI.git
cd My-AI

# Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install voice + core dependencies (or requirements-dev.txt for pytest + ruff)
pip install -r requirements-voice.txt
```

To install optional system tray dependencies:
```powershell
pip install pystray pillow
```

### Option B — Standalone Installer

If building or distributing a release installer from `installer.iss`:
1. Ensure `build\Antigravity\` is freshly staged from the current root Python files and embedded Python 3.10.11 runtime.
2. Compile `installer.iss` with Inno Setup 6 (`ISCC.exe`) to produce `dist\MyAI-Setup-v1.2.0.exe`.
3. Run the installer (per-user, no admin privileges required) and launch **My AI (Text Mode)** or **My AI (Voice Mode)** from the Start Menu.

---

## 6. Configuration

Configuration is resolved in priority order:

1. **Environment variables / `.env` file** (`./.env`, `../config/.env`, `./config/.env`, `../.env`)
2. **User settings JSON** (`%APPDATA%\Antigravity\settings.json`, managed by `settings.py`)
3. **Built-in defaults** in `config.py`

| Setting Key (`settings.json`) | Env Var | Default | Purpose |
|---|---|---|---|
| `user_name` | `USER_NAME` | `"User"` | Name used in assistant prompts |
| `assistant_name` | `ASSISTANT_NAME` | `""` (displays `"My AI"`) | Custom assistant persona name |
| `primary_model` | `PRIMARY_MODEL` | `"llama-3.3-70b-versatile"` | Primary Groq chat model |
| `fallback_model` | `FALLBACK_MODEL` | `"llama-3.1-8b-instant"` | Model used on HTTP 429 rate limits |
| `whisper_model` | `WHISPER_MODEL` | `"whisper-large-v3-turbo"` | Groq Whisper STT model |
| `voice_en` | `VOICE_EN` | `"en-IN-PrabhatNeural"` | Edge-TTS English voice |
| `voice_hi` | `VOICE_HI` | `"hi-IN-MadhurNeural"` | Edge-TTS Hindi (Devanagari) voice |
| — | `CUDA_DEVICE` | `"cuda:0"` | Backward-compatibility CUDA device for `mouth.py` |
| — | `ASSISTANT_TITLE` / `ASSISTANT_LORE` / `WAKE_PHRASE` | `None` | Optional persona customization |

Inspect current settings from the CLI:
```powershell
python settings.py
```

---

## 7. API Key Setup

My AI checks for `GROQ_API_KEY` in this order:
1. Environment variable or `.env` file (development workflow)
2. Windows DPAPI encrypted store at `%APPDATA%\Antigravity\credentials.bin`

**Option 1 — `.env` (for development, gitignored):**
```env
GROQ_API_KEY=gsk_your_key_here
```

**Option 2 — Windows DPAPI store (recommended for persistent local use):**
```powershell
python -c "import credential_store as cs; cs.save_api_key(cs.prompt_for_api_key())"
```

If no key is configured at startup, `config.groq_client` stays `None` (no blocking console prompt at import time). You can call `config.reinitialize_groq_client(api_key)` from a future onboarding UI, and both `brain.py` and `ears.py` read `config.groq_client` dynamically.

---

## 8. Usage Examples

```powershell
# Text Mode
python main.py

# Voice Mode
python live_call.py

# System Tray Launcher (requires pystray + pillow)
python tray.py
```

Example commands (text or spoken):
- `"open chrome"` / `"launch vs code"` / `"open whatsapp"`
- `"kill chrome"` / `"force close spotify"` / `"chrome ko background se hata do"`
- `"take a screenshot"`
- `"lock my screen"` / `"lock my screen in 15 seconds"`
- `"volume up"` / `"volume down"` / `"mute"` / `"pause music"` / `"next track"`
- `"read my clipboard"`
- `"download https://youtube.com/watch?v=..."` / `"download this song"` (reads clipboard URL)
- `"forget"` / `"/forget"` / `"clear memory"` (Text Mode: wipes conversation history)
- `"exit"` / `"quit"` (or `"goodbye"` / `"bye"` / `"stop listening"` in Voice Mode)

---

## 9. Voice Assistant Instructions

1. Ensure a working microphone and speaker are set as your Windows defaults.
2. Run `python live_call.py` and stay quiet for ~2 seconds during ambient-noise calibration (`ears.calibrate`).
3. Speak naturally; silence ends the turn, and `ears.listen` sends in-memory WAV audio to Groq Whisper (no audio is saved to disk).
4. Responses stream sentence-by-sentence into Edge-TTS and play through `pygame`, followed by `_drain_mic()` to prevent speaker reverb from re-triggering the mic.

---

## 10. Windows Automation Capabilities

The LLM can invoke only these **8 typed tools** defined in `tools.py`:
1. `take_screenshot` — captures desktop PNG to `~/Pictures/Screenshots/`
2. `lock_screen` — locks Windows workstation (optional delay in seconds)
3. `control_media` — `volume_up`, `volume_down`, `mute_toggle`, `play_pause`, `next_track`, `prev_track`
4. `open_application` — launches via `_APP_MAP`, `PATH`, Registry App Paths, system directories, or `Get-StartApps` (`explorer.exe` without `shell=True`)
5. `close_active_window` — sends `Alt+F4` with protected-title checks
6. `switch_window` — sends `Alt+Tab`
7. `download_media` — downloads from `_ALLOWED_DOMAINS` to `~/Downloads/MyAI/`
8. `read_clipboard` — returns up to the first 200 characters of clipboard text

---

## 11. Security Architecture

- **DPAPI key encryption:** Keys saved through `credential_store.py` use Windows `CryptProtectData`/`CryptUnprotectData` with atomic temp-file replacement (`os.replace`) and length checks on read. *(On non-Windows platforms, CI falls back to base64 obfuscation — not real encryption.)*
- **No arbitrary shell tool:** `tools.py` exposes no `exec`, `eval`, or `cmd.exe /c` tool to the LLM.
- **Process/window self-protection:** `app_controls.py` blocks closing or force-killing windows/processes matching `antigravity`, `python`, `gojo`, `powershell`, `assistant`, `my ai`, or the configured `ASSISTANT_NAME`.
- **No `shell=True` app launching:** Start menu fallback launches `explorer.exe` using an argument list and filters app names with PowerShell `-like` instead of regex `-match`.
- **Download allowlist:** `downloader.py` parses URLs via `urlparse`, enforces `http`/`https`, checks `parsed.hostname` against `_ALLOWED_DOMAINS`, blocks playlists, and caps file size at 2 GB.
- **Rotating logs & secret hygiene:** Logs write to `%LOCALAPPDATA%\MyAI\logs\myai.log` (5 MB × 3 backups). `.gitignore` and `installer.iss` exclude `.env`, credentials, model weights, logs, venvs, and local history.

See [PRIVACY_POLICY.txt](PRIVACY_POLICY.txt) for complete third-party data-flow disclosures.

---

## 12. Testing

```powershell
# Install dev dependencies
pip install -r requirements-dev.txt

# Run unit tests
pytest tests/ -v

# Run linter
ruff check .
```

Current automated coverage: **57 unit tests** across 7 test modules (`test_app_controls`, `test_commands`, `test_config_and_security`, `test_credential_store`, `test_mouth`, `test_sanitizer`, `test_tools`).

---

## 13. Packaging & Installer

- Packaging script: [installer.iss](installer.iss) (Inno Setup 6, `lzma2/max`, per-user install, `x64compatible`).
- Assets included: `assets\myai.ico` is explicitly packaged into `{app}\assets\myai.ico` for Start Menu, Desktop, and Uninstall icons.
- Excluded from installer builds: `.env`, `*.env`, `.env.*`, `credentials.*`, `*.pth`, `*.pt`, `*.index`, `*.onnx`, `legacy_rvc_assets\*`.
- **Note:** Always re-stage `build\Antigravity\app\` from the latest root Python source before compiling a new release installer.

---

## 14. Known Limitations

- **Requires internet** for Groq LLM, Groq Whisper STT, Edge-TTS, weather (`wttr.in`), and geocoding (Nominatim / `ipapi.co`).
- **Windows-focused:** `app_controls.py`, `media_controls.py`, `system_utils.py`, `winsdk` geolocation, DPAPI encryption, and `installer.iss` rely on Windows APIs.
- **No GUI onboarding window yet:** Missing API keys are handled safely (`groq_client = None`), but there is no bundled GUI wizard in this repo yet.
- **No wake-word engine or VAD yet:** Voice Mode runs continuously once launched and relies on `SpeechRecognition` energy thresholds.
- **RVC voice cloning is disabled by default** in production builds (`RVC_MODEL_NAME = ""`).

---

## 15. Troubleshooting

| Issue | Fix |
|---|---|
| `"API key not configured yet"` | Add `GROQ_API_KEY=gsk_...` to `.env` or run the DPAPI save snippet in Section 7 |
| `PyAudio` fails to install or open mic | Confirm Python 3.10 x64 and check Windows microphone permissions |
| Voice Mode triggers on its own speaker output | Lower speaker volume or use headphones; `_drain_mic()` uses a 0.6s settle window |
| `yt-dlp` MP3 extraction fails | Install FFmpeg and ensure it is on your system `PATH` |
| `tray.py` opens Text Mode directly | Install optional tray packages: `pip install pystray pillow` |
| `force_kill_app` refuses to close an app | Protected names (`python`, `powershell`, `antigravity`, etc.) are blocked by design |

---

## 16. Repository Structure

```text
My-AI/
├── main.py                      # Text mode entry point
├── live_call.py                 # Voice mode entry point
├── tray.py                      # System tray launcher
├── brain.py                     # LLM engine, prompt builder, history, world context
├── commands.py                  # Layer 1 deterministic command router
├── tools.py                     # Layer 2 typed LLM tool schemas & dispatcher
├── ears.py                      # Microphone calibration & Groq Whisper STT
├── mouth.py                     # Edge-TTS + pygame playback (optional RVC fallback)
├── app_controls.py              # Win32 window & app control
├── media_controls.py            # Windows virtual media/volume keys
├── screen_utils.py              # Screenshot capture
├── system_utils.py              # Immediate/delayed screen lock
├── downloader.py                # Allowlisted background yt-dlp downloader
├── config.py                    # Authoritative v1.2.0 runtime configuration
├── settings.py                  # JSON user settings store (%APPDATA%\Antigravity)
├── credential_store.py          # Windows DPAPI encrypted API key store
├── logger.py                    # Rotating file logger (%LOCALAPPDATA%\MyAI\logs)
├── fix_fairseq.py               # Optional RVC fairseq patcher (zoro_env310)
├── stress_test.py               # Randomized LLM QA harness
├── installer.iss                # Inno Setup 6 installer script
├── assets/                      # App icons (myai.ico, myai_icon.jpg)
├── docs/                        # Historical v1.1.0 technical dossier & audit report
├── tests/                       # 57 automated unit tests
├── .github/workflows/ci.yml     # Windows CI: ruff, pytest, secret scan
├── requirements*.txt            # Tiered dependency manifests
├── CHANGELOG.md
├── LICENSE.txt
└── PRIVACY_POLICY.txt
```

---

## 17. Future Roadmap

- GUI desktop app with first-run API key onboarding wizard
- Local wake-word detection and Silero VAD
- Auto-updater and code-signed Windows installer
- Broader integration tests for voice streaming and packaged installs
- Optional offline LLM / local TTS fallback mode

---

## Historical Documents & Policies

- [CHANGELOG.md](CHANGELOG.md) — version history
- [PRIVACY_POLICY.txt](PRIVACY_POLICY.txt) — data collection and third-party services
- [LICENSE.txt](LICENSE.txt) — MIT License and third-party notices
- [docs/ANTIGRAVITY_TECHNICAL_DOSSIER.md](docs/ANTIGRAVITY_TECHNICAL_DOSSIER.md) — historical v1.1.0 technical dossier
- [docs/MY_AI_RELEASE_READINESS_AUDIT_v1.1.0.md](docs/MY_AI_RELEASE_READINESS_AUDIT_v1.1.0.md) — historical v1.1.0 release readiness audit
