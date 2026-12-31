# Changelog

All notable changes to **My AI (Project Antigravity)** are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

---

## [1.2.0] — Unreleased

### Added
- **Settings Integration**: Connected `settings.py` into `config.py` via `_cfg()`
  (priority: env/`.env` → `%APPDATA%\Antigravity\settings.json` → built-in defaults).
- **Expanded Unit Tests**: Added `tests/test_config_and_security.py` covering
  configuration precedence, CUDA compatibility exports, `downloader._is_safe_url()`
  allowlist/spoofing edge cases, `settings.py` persistence/corruption fallback,
  and `None`-client guards for `brain.py` and `ears.py` (57 total tests).

### Changed
- **Configuration Single Source of Truth**: Aligned `APP_VERSION` (`1.2.0`),
  `PRIMARY_MODEL` (`llama-3.3-70b-versatile`), `USER_NAME` (`User`), and
  `USER_AGENT_STRING` (`MyAIAssistant/1.2.0`) across `config.py`, `settings.py`,
  `installer.iss`, and `README.md`.
- **Dynamic Groq Client Lookup**: Updated `brain.py`, `ears.py`, and
  `stress_test.py` to read `config.groq_client` dynamically (with graceful
  handling when `None`) so `reinitialize_groq_client()` takes effect everywhere.
- **Downloads Directory**: Changed default `DOWNLOADS_DIR` to `~/Downloads/MyAI`.
- **Onboarding Readiness**: Updated `config.py` so `groq_client` can be `None`
  at startup when no API key is present and re-initialized later via
  `reinitialize_groq_client(api_key)` (which now rejects empty keys).
- **Rotating Production Logs**: Updated `logger.py` to use `RotatingFileHandler`
  (5 MB × 3 backups) under `%LOCALAPPDATA%\MyAI\logs\myai.log` (logger name `myai`).
- **Command Router Cleanup**: Consolidated duplicated kill-app regex logic in
  `commands.py` to reuse `_extract_kill_app_name()`.
- **Repository Cleanup & Docs**: Moved historical v1.1.0 audit/dossier reports
  to `docs/`, rewrote `README.md` with accurate cloud/local disclosures, updated
  `PRIVACY_POLICY.txt` (`wttr.in`, `ipapi.co`, `~/Downloads/MyAI`, rotating logs),
  expanded `.gitignore`, and updated repository links to
  `https://github.com/karan-builds07/My-AI`.

### Security
- **Removed `shell=True`**: Changed `app_controls.py` StartApps launch to an
  argument list (`["explorer.exe", f"shell:AppsFolder\\{appid}"]`) and switched
  PowerShell `Get-StartApps` filtering from regex `-match` to `-like`.
- **Hardened URL Allowlist**: Updated `downloader._is_safe_url()` to validate
  `http`/`https` scheme and use `parsed.hostname`.
- **Hardened DPAPI Store**: Updated `credential_store.py` to use
  `ctypes.create_string_buffer`, validate blob header/body lengths on read, and
  write credential blobs atomically via temp file + `os.replace`.

### Fixed
- **RVC Backward Compatibility**: Restored `CUDA_DEVICE` and `is_cuda_available()`
  in `config.py` so `mouth.py` and `tests/test_mouth.py` import cleanly while
  keeping RVC disabled by default in production (`RVC_MODEL_NAME = ""`).
- **Installer Icon Packaging**: Added `assets\myai.ico` to `installer.iss`
  `[Files]` so Start Menu, Desktop, and Uninstall icons exist on installed systems.
- **Lint Compliance**: Replaced blind `except Exception` handlers in `config.py`
  and `downloader.py` with specific exception tuples.
- **Line Endings**: Normalized `tests/test_credential_store.py` to LF with a
  trailing newline (resolved a `ruff 0.16.7` format-check panic).

---

## [1.1.0] — 2026-09-17

### Security
- **DPAPI Credential Store**: Replaced plaintext `.env` key storage with Windows
  Data Protection API (DPAPI) hardware-bound encryption (`credential_store.py`).
  API keys are now stored as encrypted blobs in `%APPDATA%\Antigravity\credentials.bin`,
  accessible only to the current Windows user.
- **First-Run Onboarding Wizard**: Application no longer crashes on missing API key.
  Interactive CLI prompts users to enter and securely store their Groq API key once.
- **Download Domain Whitelist**: `downloader.py` now validates all download URLs against
  a trusted media domain allowlist, blocking prompt-injection attacks targeting
  arbitrary external URLs.
- **Installer Credential Exclusion**: `.env`, credential files, and all neural model
  weights (`.pth`, `.pt`, `.index`) are explicitly excluded from the Inno Setup build.

### Changed
- **Identity Neutralization**: Removed all hardcoded "Gojo" / Jujutsu Kaisen anime
  persona references from source code, prompts, and configuration. The assistant now
  defaults to `ASSISTANT_NAME = None`, `ASSISTANT_LABEL = "My AI"`.
- **Configurable Identity**: All persona elements (name, title, lore, wake phrase)
  are now controlled exclusively through environment variables or a future profile
  system — no code changes required.
- **Exit Phrases Updated**: Voice mode now recognizes natural exit phrases: `quit`,
  `goodbye`, `bye`, `stop listening` in addition to `shut down` and `exit`.
- **Voice Retry Logic**: Voice call loop now retries AI server calls up to 3 times
  with user feedback before giving up, surviving brief network interruptions.
- **Installer Version**: `installer.iss` updated from `1.0.0` to `1.1.0`.
- **Pinned Dependencies**: All `requirements-*.txt` files updated to exact pinned
  versions for deterministic production builds.

### Added
- `APP_VERSION = "1.1.0"` constant in `config.py` as single source of truth for
  application version (mirrors `installer.iss`).
- `legacy_rvc_assets/` directory: Legacy RVC checkpoint files (`gojo.pth`,
  `rmvpe.pt`, `hubert_base.pt`, `gojo.index`, `gojo.wav`) isolated from the main
  project tree and excluded from the installer build pipeline.
- `LICENSE.txt`: MIT License with accurate third-party attributions.
- `CHANGELOG.md`: This file.
- `PROJECT_DEEP_DIVE_AND_RATING.md`: Comprehensive technical audit and domain ratings.
- `PROJECT_EXECUTIVE_SUMMARY_AND_ROADMAP.md`: Executive status report for stakeholders.

### Fixed
- `live_call.py` — Version banner now displays `MY AI v1.1.0` correctly.
- `config.py` — Whisper model correctly identified as `whisper-large-v3-turbo`.

---

## [1.0.0] — 2026-09-14

### Added
- Initial production-ready release of Project Antigravity (My AI).
- Dual interaction modes: Text Console (`main.py`) and Hands-Free Voice Call (`live_call.py`).
- Dual-route intent orchestration: deterministic regex pre-filter (`commands.py`) +
  Groq LLM function calling (`tools.py` / `brain.py`).
- Windows OS automation: app launch/close, volume control, media keys, screenshot,
  workstation lock, and media download.
- Pipelined streaming TTS via Microsoft Edge-TTS + Pygame with sentence-chunked
  synthesis for sub-800ms Time-To-First-Audio (TTFA).
- Groq Whisper cloud STT (`whisper-large-v3-turbo`) via `ears.py`.
- Optional local RVC voice cloning pipeline via `mouth.py` (requires CUDA GPU + `.pth` weights).
- Embedded Python 3.10.11 standalone runtime (163.55 MB, 97.7% reduction from dev env).
- Inno Setup standalone installer (`Antigravity-Setup.exe`, 56.89 MB) with per-user
  non-admin installation and Start Menu / Desktop shortcuts.
- 45 automated unit tests across 6 test modules (100% passing).
- Structured tiered dependency requirements (`-core`, `-voice`, `-rvc`, `-dev`).
- Rotating log output to `antigravity.log` via `logger.py`.
- Conversation history persistence with thread-safe JSON serialization.
- Real-time world context injection (time, geolocation, weather) into LLM prompts.
- HTTP 429 rate-limit handling with automatic fallback model (`llama-3.1-8b-instant`).
- CJK artifact and AI vendor brand scrubbing in `_sanitize_response()`.
