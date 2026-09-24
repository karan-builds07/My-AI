<div align="center">

# 🤖 My AI
### Local-First Windows Desktop AI Assistant

**Voice & Text | Sub-800ms Response | Native OS Control | Zero Telemetry**

[![Version](https://img.shields.io/badge/version-1.1.0-blue?style=flat-square)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.10-green?style=flat-square)](https://python.org)
[![Tests](https://img.shields.io/badge/tests-45%20passed-brightgreen?style=flat-square)](tests/)
[![License](https://img.shields.io/badge/license-MIT-orange?style=flat-square)](LICENSE.txt)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-blue?style=flat-square)](https://www.microsoft.com/windows)
[![GitHub](https://img.shields.io/badge/GitHub-Karan728378%2FMy--AI-black?style=flat-square&logo=github)](https://github.com/Karan728378/My-AI)

</div>

---

## What is My AI?

**My AI** is an embodied, local-first desktop AI assistant for Windows. Unlike browser-based chatbots (ChatGPT, Claude, Gemini Web) that are sandboxed and cannot interact with your computer, My AI operates **directly inside your Windows operating system**.

It combines ultra-low-latency cloud AI (Groq LPUs) with physical OS automation — giving you a voice-controlled assistant that can **actually do things** on your machine.

---

## ✨ Features

| Feature | Description |
|---|---|
| **💬 Text Mode** | Interactive streaming console with conversation memory |
| **🎙️ Voice Mode** | Hands-free speech-in / speech-out with sub-800ms response |
| **🔊 Volume Control** | "Set volume to 40" — adjusts Windows master volume instantly |
| **📱 App Launcher** | "Open Spotify / VS Code / Chrome" — launches apps by name |
| **❌ App Closer** | "Close Notepad" — safely terminates applications |
| **📸 Screenshots** | "Take a screenshot" — captures multi-monitor desktop |
| **🔒 Workstation Lock** | "Lock my screen" — locks Windows instantly |
| **📥 Media Download** | "Download [YouTube URL]" — saves video/audio to Downloads |
| **🌍 World Awareness** | Real-time time, location, and weather injected into every prompt |
| **🔐 Secure Keys** | API keys encrypted with Windows DPAPI — never stored as plaintext |

---

## 🚀 Quick Start

### Option 1 — Standalone Installer (Recommended for End Users)

1. Download `MyAI-Setup-v1.1.0.exe` from [Releases](../../releases)
2. Run the installer — no admin rights required
3. Launch **My AI (Text Mode)** or **My AI (Voice Mode)** from the Start Menu
4. On first launch, paste your free [Groq API key](https://console.groq.com/keys) when prompted

### Option 2 — Run from Source (Developers)

**Prerequisites:**
- Windows 10 or 11 (64-bit)
- Python 3.10.x ([download](https://www.python.org/downloads/release/python-31011/))
- A free [Groq API key](https://console.groq.com/keys)
- A microphone (for Voice Mode only)

```bash
# Clone the repository
git clone https://github.com/project-antigravity/my-ai.git
cd my-ai

# Install dependencies
pip install -r requirements-voice.txt

# Run text mode
python main.py

# Run voice mode
python live_call.py

# Run system tray launcher
python tray.py
```

---

## 🏗️ Architecture

```
User Input (Text or Voice)
        │
        ▼
┌─────────────────────────────┐
│    commands.py              │  ← Deterministic regex router
│    Zero-latency, $0 cost    │    Matches 20+ command patterns
│    <10ms execution          │    No LLM call required
└──────────┬──────────────────┘
           │ No match → routes to LLM
           ▼
┌─────────────────────────────┐
│    brain.py                 │  ← Groq LLM (openai/gpt-oss-120b)
│    tools.py                 │    Structured JSON function calling
│    Streaming response       │    Automatic 429 fallback model
└──────────┬──────────────────┘
           │
           ▼
   Windows OS Automation
   app_controls, media_controls,
   screen_utils, system_utils,
   downloader
```

**Voice Pipeline (sub-800ms TTFA):**
```
Mic → PyAudio → Groq Whisper STT → brain.think_stream()
                                          │
                              Sentence boundaries detected
                                          │
                              Edge-TTS synthesis queued ──→ pygame playback
                              (while LLM keeps generating)
```

---

## 📁 Project Structure

```
my-ai/
├── main.py              # Text mode entry point
├── live_call.py         # Voice mode entry point
├── tray.py              # System tray launcher
├── brain.py             # LLM engine & prompt builder
├── commands.py          # Deterministic regex command router
├── tools.py             # LLM function calling schemas
├── ears.py              # Microphone capture & Whisper STT
├── mouth.py             # Edge-TTS speech synthesis
├── app_controls.py      # Windows app launch/close (Win32)
├── media_controls.py    # Volume & media key control
├── screen_utils.py      # Screenshot capture
├── system_utils.py      # Workstation lock
├── downloader.py        # yt-dlp media downloader
├── config.py            # Central configuration & constants
├── credential_store.py  # Windows DPAPI key encryption
├── settings.py          # JSON user settings manager
├── logger.py            # Structured rotating logs
├── installer.iss        # Inno Setup packaging script
├── tests/               # 45 automated unit tests
└── legacy_rvc_assets/   # Optional RVC voice cloning assets (not shipped)
```

---

## 🔒 Security & Privacy

- **Zero plaintext credentials**: API keys are encrypted with Windows DPAPI (`CryptProtectData`), bound to your Windows login session.
- **No telemetry**: The app collects zero analytics, usage stats, or personal data.
- **No shell execution**: All OS actions use structured typed function schemas — no `eval`, no `cmd.exe /c`.
- **Download allowlist**: Media downloads are restricted to trusted domains (YouTube, Vimeo, SoundCloud, etc.).
- **Process protection**: The app cannot close itself, Python processes, or your IDE.

See [PRIVACY_POLICY.txt](PRIVACY_POLICY.txt) for the full data disclosure.

---

## 🛠️ Development

```bash
# Install dev dependencies (includes linting + testing)
pip install -r requirements-dev.txt

# Run all 45 unit tests
pytest tests/ -v

# Run linter
ruff check .

# View user settings
python settings.py
```

---

## 📋 Requirements

| Component | Requirement |
|---|---|
| OS | Windows 10 or 11 (64-bit) |
| Python | 3.10.x (not required for installer version) |
| Internet | Required for LLM, STT, and TTS (cloud-based) |
| Microphone | Required for Voice Mode only |
| GPU | Optional — only for RVC voice conversion |
| Groq API Key | Free at [console.groq.com](https://console.groq.com/keys) |

---

## 📝 Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history.

---

## 📄 License

MIT License — see [LICENSE.txt](LICENSE.txt) for full text.

Third-party services (Groq, Edge TTS, Whisper) are subject to their own terms of service.

---

<div align="center">
Built with ❤️ by Project Antigravity
</div>
