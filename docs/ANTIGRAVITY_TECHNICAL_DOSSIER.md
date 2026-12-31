# PROJECT ANTIGRAVITY — TECHNICAL DOSSIER
**The Definitive Architecture, Implementation, and Research Source of Truth**

* **Document Version:** 1.1.0 (Audit Correction Pass — September 17, 2026)
* **As of Date:** September 16, 2026
* **Target Audience:** Systems Architects, Machine Learning Engineers, Voice Engineers, Security Auditors, AI Pair Programmers
* **Repository Path:** `C:\project antigravity`
* **Maintainer:** Project Antigravity Core Team

---

## 0. PREAMBLE & TRUTH HIERARCHY

This dossier serves as the master technical specification and empirical baseline for **Project Antigravity**, an embodied, local-first multimodal Windows desktop AI assistant.

### 0.1 Fact vs. Proposal Classification Taxonomy
To eliminate ambiguity between what is currently operational and what is planned or proposed, every assertion, capability, and subsystem across this document adheres to the following strict classification labels:

* `[CURRENT]`: Actually implemented, active in the codebase, and verified via automated test suites or filesystem inspections.
* `[PARTIAL]`: Exists in code and runs, but contains known edge cases, incomplete error handling, or operational limitations.
* `[EXPERIMENTAL]`: Implemented in the source tree but not stabilized or validated for production deployment (e.g., local RVC GPU inference).
* `[PLANNED]`: Architecturally decided and scheduled, but with zero code currently written.
* `[RESEARCH]`: External technologies, academic papers, or competitive benchmarks under evaluation.
* `[PROPOSED]`: Architectural recommendations and designs authored in this dossier, requiring engineering sign-off prior to implementation.

### 0.2 Source of Truth Precedence
When discrepancies occur between project artifacts, truth is evaluated strictly in this order:
1. **Actual Source Code** (`*.py`, `installer.iss`, `*.bat`).
2. **Empirical Runtime Measurements** (Live process benchmarks, filesystem disk audits, OS telemetry).
3. **Automated Test Assertions** (`tests/test_*.py`, `unittest`, `ruff`).
4. **Historical Project Reports** (`*.md` files in project root).
5. **External Official Documentation & Research** (Vendor API specs, PyTorch docs, GitHub repos).
6. **Architectural Proposals** (`[PROPOSED]` sections of this dossier).

### 0.3 Known Documentation Conflicts & Resolution
Older markdown reports in the root directory reflect previous phases of development. For clarity and audit compliance, the following discrepancies are explicitly reconciled:
* **Assistant Identity:** Early documentation (`GOJO_CURRENT_STATE.md`, `MARKET_READINESS_AUDIT.md`) described the assistant as hardcoded to "Satoru Gojo" from Jujutsu Kaisen. **Resolution:** `[CURRENT]` The identity refactor has excised Gojo persona, anime lore, and hardcoded naming fallbacks from all source files. The engine defaults to `ASSISTANT_NAME = None`, `ASSISTANT_LABEL = "My AI"`. `RVC_MODEL_NAME` now defaults to `""` (empty string); the `gojo.pth`/`gojo.index`/`gojo.wav` assets remain on disk as technical artifacts but are NOT loaded by default - RVC voice conversion is disabled unless `RVC_MODEL_NAME` is explicitly set in `.env`. The `build/Antigravity/app/` directory has been regenerated from current source and successfully packaged, representing the clean "My AI" baseline.
* **Installer Status:** Several audit reports (`DEPLOYMENT_DEPENDENCY_AUDIT.md`, `PROJECT_STATUS.md`) listed the production installer as "pending" or "Phase 5". **Resolution:** `[CURRENT]` The standalone Inno Setup installer (`installer.iss`) was compiled into `dist\Antigravity-Setup.exe` (56.89 MB) and successfully passed User Acceptance Testing (UAT) on an isolated Windows test path (`C:\Users\<user>\AppData\Local\Programs\Antigravity`).
* **Environment Sizes:** Historical reports estimated environments inconsistently. **Resolution:** `[CURRENT]` Measured filesystem sizes on September 16, 2026, establish ground truth:
  * Development Environment (`zoro_env310`): **7,096.77 MB** (6.930 GB), 39,451 files.
  * Production Virtual Environment (`production_env`): **178.43 MB** (0.174 GB), 6,996 files.
  * Embedded Staged Runtime (`build\Antigravity\runtime`): **163.55 MB** (0.160 GB), 3,825 files.
  * Standalone Inno Setup Installer (`dist\Antigravity-Setup.exe`): **56.89 MB** (59,652,904 bytes).
  * Neural Model Weights (`.\*.pth`, `.\*.pt`, `.\*.index`): **253.82 MB** across 5 files.

---

## 1. FULL SOURCE CODE AUDIT

```mermaid
graph TD
    subgraph UI_Entry_Points ["Entry Points"]
        MainPy["main.py (Text Mode)"]
        LiveCallPy["live_call.py (Voice Mode)"]
        StressTestPy["stress_test.py (QA Harness)"]
    end

    subgraph Core_Routing ["Orchestration & Reasoning"]
        ConfigPy["config.py (Env / Config)"]
        BrainPy["brain.py (LLM / System Prompt)"]
        CommandsPy["commands.py (Regex / Dispatch)"]
        ToolsPy["tools.py (OpenAI / Groq Schemas)"]
        LoggerPy["logger.py (Logging)"]
    end

    subgraph Perceptual_Subsystems ["Perceptual I/O"]
        EarsPy["ears.py (Microphone / Whisper STT)"]
        MouthPy["mouth.py (Edge-TTS / Pygame / RVC)"]
    end

    subgraph OS_Automation ["Windows Automation Drivers"]
        AppControls["app_controls.py (Win32 / Taskkill)"]
        MediaControls["media_controls.py (Virtual Keys)"]
        SystemUtils["system_utils.py (Workstation Lock)"]
        ScreenUtils["screen_utils.py (PyAutoGUI Snap)"]
        Downloader["downloader.py (yt-dlp Engine)"]
    end

    MainPy --> ConfigPy
    MainPy --> BrainPy
    MainPy --> CommandsPy
    MainPy --> LoggerPy

    LiveCallPy --> EarsPy
    LiveCallPy --> MouthPy
    LiveCallPy --> BrainPy
    LiveCallPy --> CommandsPy
    LiveCallPy --> ConfigPy

    BrainPy --> ToolsPy
    BrainPy --> ConfigPy
    BrainPy --> LoggerPy

    CommandsPy --> AppControls
    CommandsPy --> MediaControls
    CommandsPy --> SystemUtils
    CommandsPy --> ScreenUtils
    CommandsPy --> Downloader
    CommandsPy --> ConfigPy

    ToolsPy --> AppControls
    ToolsPy --> MediaControls
    ToolsPy --> SystemUtils
    ToolsPy --> ScreenUtils
    ToolsPy --> Downloader

    EarsPy --> ConfigPy
    EarsPy --> LoggerPy

    MouthPy --> ConfigPy
    MouthPy --> LoggerPy
```

### 1.1 Detailed Module Audit

#### 1.1.1 `config.py` `[CURRENT]`
* **Purpose:** Centralized configuration provider and environment variable loader. Serves as the single source of truth for API keys, identity parameters, model selections, file paths, and hardware detection.
* **Inputs:** Local `.env` files (searches `.\.env`, `..\config\.env`, `.\config\.env`, `..\.env`), system environment variables.
* **Outputs:** Global configuration constants (`GROQ_API_KEY`, `groq_client`, `ASSISTANT_NAME`, `IS_NAME_CONFIGURED`, `ASSISTANT_LABEL`, `PRIMARY_MODEL`, `FALLBACK_MODEL`, `WHISPER_MODEL`, `VOICE_EN`, `VOICE_HI`, `RVC_MODEL_PATH`, `RVC_INDEX_PATH`, etc.).
* **Dependencies:** `os`, `groq.Groq`, `logger.log`, optional `torch`.
* **Public Functions / Classes:** `is_cuda_available() -> bool`.
* **Callers:** Practically all application modules (`brain`, `ears`, `mouth`, `commands`, `tools`, `main`, `live_call`, `app_controls`, `screen_utils`, `downloader`).
* **External APIs:** Groq API initialization.
* **Files Read:** `.env` key-value pairs.
* **Files Written:** None.
* **Security Implications:** Exposes raw `GROQ_API_KEY` in process memory after decryption. DPAPI storage implemented in `credential_store.py`.
* **Failure Modes / Fallbacks:** `[CURRENT]` If `GROQ_API_KEY` is absent from `.env` and environment, checks DPAPI credential store (`%APPDATA%\\Antigravity\\credentials.bin`). If store is also empty, runs interactive first-run CLI prompt. If DPAPI itself fails, raises a clear actionable `RuntimeError` with recovery instructions.
* **Performance:** Synchronous disk read on module import (<2ms).
* **Tier:** Essential for **Core**, **Voice**, **RVC**, and **Development**.

#### 1.1.2 `brain.py` `[CURRENT]`
* **Purpose:** Core LLM reasoning engine, prompt builder, conversation history serializer, and Groq tool execution coordinator.
* **Inputs:** User textual query (`user_text: str`), active conversation history, live world state (time, geolocation via Windows SDK, weather via Open-Meteo).
* **Outputs:** Streaming token generator (`think_stream`) yielding cleaned sentences, full response string (`think`).
* **Dependencies:** `groq`, `requests`, `winsdk.windows.devices.geolocation`, `config`, `logger`, `tools`.
* **Public Functions:** `think(user_text)`, `think_stream(user_text)`, `clear_history()`.
* **Internal Functions:** `_build_system_prompt()`, `_load_history()`, `_save_history()`, `_sanitize_response()`, `_get_location()`, `_get_weather()`.
* **Callers:** `main.py`, `live_call.py`, `stress_test.py`.
* **External APIs:** Groq Chat Completions API (`openai/gpt-oss-120b`, fallback `llama-3.1-8b-instant`), Open-Meteo API.
* **Files Read/Written:** `conversation_history.json` (thread-safe locking via `threading.Lock`).
* **Security Implications:** Unsanitized LLM responses execute arbitrary tools. System prompt contains jailbreak protections.
* **Failure Modes / Fallbacks:** Catches 429 rate limits on `PRIMARY_MODEL` and transparently invokes `FALLBACK_MODEL`. Sanitizes CJK characters and AI vendor branding.
* **Tier:** Essential for **Core**, **Voice**, **RVC**, and **Development**.

#### 1.1.3 `ears.py` `[CURRENT]`
* **Purpose:** Audio acquisition, ambient noise energy calibration, and cloud transcription via Groq Whisper.
* **Inputs:** Microphone stream via `speech_recognition.Microphone`.
* **Outputs:** Cleaned transcript string `text` or `None`.
* **Dependencies:** `speech_recognition`, `pyaudio`, `config`, `logger`.
* **Public Functions:** `calibrate(source, duration=2.0)`, `listen(source, timeout=None, phrase_time_limit=15)`.
* **Callers:** `live_call.py`.
* **External APIs:** Groq Audio Transcriptions API (`whisper-large-v3-turbo`).
* **Files Read/Written:** Generates in-memory WAV byte stream (`audio.get_wav_data()`).
* **Security Implications:** Continuous microphone capture in memory. Audio transmitted to Groq cloud.
* **Failure Modes / Fallbacks:** Floored energy threshold (`_MIN_ENERGY_THRESHOLD = 300`) avoids dead-room sensitivity traps. Returns `None` on silence/timeout.
* **Tier:** Essential for **Voice** and **RVC**. Unused in headless **Core**.

#### 1.1.4 `mouth.py` `[CURRENT]`
* **Purpose:** Single source of truth for text-to-speech synthesis, slang normalization, optional RVC neural voice conversion, and audio playback.
* **Inputs:** Text strings or sentence iterators.
* **Outputs:** Audio playback through default Windows audio output device.
* **Dependencies:** `edge_tts`, `pygame.mixer`, `config`, `logger`, optional `rvc_python.modules.vc.modules.VC`.
* **Public Functions:** `speak(text)`, `speak_fast(text, voice, rate)`, `speak_stream(sentence_iter, voice, rate)`, `fix_slang_pronunciation(text)`.
* **Callers:** `main.py`, `live_call.py`.
* **External APIs:** Microsoft Edge-TTS WebSocket endpoints.
* **Files Read/Written:** Writes temporary base MP3 (`assistant_base_*.mp3`) and final converted WAV (`assistant_final_*.wav`) via `tempfile.NamedTemporaryFile`, purged in `finally` blocks.
* **Security Implications:** Runs remote audio through local Pygame playback engine.
* **Failure Modes / Fallbacks:** If RVC inference fails or CUDA is unavailable, falls back instantly to direct base Edge-TTS playback.
* **Tier:** `speak_fast` and `speak_stream` require **Voice**. High-quality RVC pipeline requires **RVC**.

#### 1.1.5 `commands.py` `[CURRENT]`
* **Purpose:** Deterministic pre-filter router utilizing a decorator-based plugin architecture to intercept command intents before hitting the LLM.
* **Inputs:** Raw user text input.
* **Outputs:** Intercepted execution confirmation message, or unmodified user text for LLM bypass.
* **Dependencies:** `pyperclip`, `app_controls`, `downloader`, `media_controls`, `screen_utils`, `system_utils`, `config`, `logger`.
* **Public Functions:** `command(name, trigger_words, keyword_phrases)`, `process(text)`.
* **Callers:** `main.py`, `live_call.py`.
* **Files Read/Written:** Clipboard reads via `pyperclip`.
* **Security Implications:** Bypasses LLM safety checks to execute local system actions immediately upon keyword match.
* **Tier:** Essential for **Core**, **Voice**, **RVC**, and **Development**.

#### 1.1.6 `tools.py` `[CURRENT]`
* **Purpose:** Native Groq / OpenAI function calling schema specifications and runtime execution dispatcher.
* **Inputs:** Tool name (`fn_name: str`), tool arguments (`args: dict`).
* **Outputs:** Tuple of `(success: bool, output_message: str)`.
* **Dependencies:** `pyperclip`, `app_controls`, `downloader`, `media_controls`, `screen_utils`, `system_utils`, `logger`.
* **Public Functions:** `execute_tool(name, arguments)`, `TOOL_DEFINITIONS`.
* **Callers:** `brain.py` (during Groq tool calling follow-up loop).
* **Tier:** Essential for **Core**, **Voice**, and **Development**.

#### 1.1.7 `app_controls.py` `[CURRENT]`
* **Purpose:** Windows process automation, foreground window inspection, fuzzy application launching, window termination (Alt+F4), and silent process killing (`taskkill`).
* **Inputs:** Application names, window titles.
* **Outputs:** Boolean operation status.
* **Dependencies:** `ctypes.windll.user32`, `subprocess`, `os`, `sys`, `config`, `logger`.
* **Public Functions:** `open_app(app_name)`, `close_window()`, `force_kill_app(app_name)`, `switch_window()`, `is_own_terminal_active()`, `get_active_window_title()`.
* **Security Guardrails:** Hardcoded blacklist blocks killing or closing protected processes (`"antigravity"`, `"python"`, `"gojo"`, `"powershell"`, `"assistant"`, `"my ai"`, and dynamically configured `ASSISTANT_NAME`).
* **Failure Modes / Fallbacks:** Falls back from executable path resolution to `shell:AppsFolder` UWP searching via PowerShell.
* **Tier:** Essential for **Core**.

#### 1.1.8 `media_controls.py` `[CURRENT]`
* **Purpose:** System-wide media key emulation via Win32 Virtual Key codes.
* **Inputs:** Step counts, mute/play toggles.
* **Outputs:** Synthesized Windows keyboard events.
* **Dependencies:** `ctypes.windll.user32`, `logger`.
* **Public Functions:** `volume_up(steps)`, `volume_down(steps)`, `mute_toggle()`, `play_pause()`, `next_track()`, `prev_track()`.
* **Tier:** Essential for **Core**.

#### 1.1.9 `system_utils.py` `[CURRENT]`
* **Purpose:** Windows workstation locking with immediate or asynchronous non-blocking countdown timers.
* **Inputs:** Delay in seconds.
* **Outputs:** Scheduled timer or direct Win32 API execution.
* **Dependencies:** `ctypes.windll.user32.LockWorkStation`, `threading.Timer`, `logger`.
* **Public Functions:** `lock_screen(delay=0)`.
* **Tier:** Essential for **Core**.

#### 1.1.10 `screen_utils.py` `[CURRENT]`
* **Purpose:** Desktop screen capture and persistence.
* **Inputs:** None (captures primary display buffer).
* **Outputs:** Timestamped PNG file saved to `Pictures\Screenshots`.
* **Dependencies:** `pyautogui`, `config`, `logger`.
* **Public Functions:** `take_screenshot()`.
* **Security Implications:** Captures sensitive on-screen data (passwords, bank info, private messages) to disk in plaintext.
* **Tier:** Essential for **Core**.

#### 1.1.11 `downloader.py` `[CURRENT]`
* **Purpose:** YouTube and media downloading engine leveraging `yt-dlp`.
* **Inputs:** URL string, audio extraction flag.
* **Outputs:** MP4 video or MP3 audio saved to user `Downloads` directory.
* **Dependencies:** `yt-dlp`, `threading`, `config`, `logger`.
* **Public Functions:** `download(url, audio_only=False)`.
* **Security Guardrails:** Enforces a strict 2 GB size cap (`_MAX_FILESIZE = 2 * 1024 * 1024 * 1024`), disables playlist scraping (`noplaylist: True`), and deduplicates concurrent URL requests.
* **Tier:** Essential for **Core**.

#### 1.1.12 `logger.py` `[CURRENT]`
* **Purpose:** Diagnostic logging framework writing to local log files and standard error.
* **Inputs:** Log messages, exceptions, log levels.
* **Outputs:** Formatted log strings appended to `antigravity.log`.
* **Dependencies:** `logging`, `os`, `sys`.
* **Public Functions:** `log` (configured singleton logger).
* **Files Read/Written:** `antigravity.log` (searches `..\logs` or local root).
* **Tier:** Essential for **Core**, **Voice**, **RVC**, and **Development**.

#### 1.1.13 `live_call.py` `[CURRENT]`
* **Purpose:** Continuous voice-in, voice-out hands-free interactive call loop.
* **Inputs:** Real-time spoken microphone audio.
* **Outputs:** Synthesized speech output streamed sentence-by-sentence.
* **Dependencies:** `ears`, `mouth`, `brain`, `commands`, `speech_recognition`, `config`, `logger`.
* **Internal Functions:** `_drain_mic(recognizer, settle_seconds=0.6)` (suppresses room reverb and speaker self-echo).
* **Callers:** User CLI execution, `Antigravity_Voice.bat`.
* **Tier:** Essential for **Voice** and **RVC**.

#### 1.1.14 `main.py` `[CURRENT]`
* **Purpose:** Primary interactive text console loop (Text-In -> Text-Out).
* **Inputs:** Standard input strings.
* **Outputs:** Standard output terminal streaming responses.
* **Dependencies:** `brain`, `commands`, `config`, `logger`.
* **Public Functions:** `main()`.
* **Callers:** User CLI execution, `Antigravity.bat`.
* **Tier:** Essential for **Core**.

#### 1.1.15 `fix_fairseq.py` `[CURRENT]`
* **Purpose:** Standalone patch script that dynamically resolves Hydra dataclass field assignment bugs in `fairseq` within Python 3.10 virtual environments.
* **Inputs:** `zoro_env310\Lib\site-packages\fairseq\dataclass\*.py`.
* **Outputs:** In-place file modification.
* **Tier:** Required only for **RVC** development setup.

#### 1.1.16 `stress_test.py` `[CURRENT]`
* **Purpose:** Automated QA harness that uses Groq to synthesize 100 dynamic multi-domain edge-case questions and audits response stability, hallucination rates, and latency.
* **Outputs:** `stress_test_results.json`.
* **Tier:** **Development** QA harness.

---

## 2. COMPLETE SYSTEM ARCHITECTURE

### 2.1 Complete System Lifecycle: Bootstrap to Shutdown

```mermaid
sequenceDiagram
    autonumber
    participant User as User / OS
    participant Launcher as Antigravity.bat
    participant EmbeddedPy as runtime\python.exe
    participant AppConfig as app\config.py
    participant Router as app\commands.py
    participant Brain as app\brain.py
    participant GroqAPI as Groq Cloud API
    participant Tools as Windows Win32 API

    User->>Launcher: Executes Desktop Shortcut / Antigravity.bat
    Launcher->>EmbeddedPy: Launches with isolated sys.path (app\main.py)
    EmbeddedPy->>AppConfig: Loads config\.env & validates GROQ_API_KEY
    alt Key Missing
        AppConfig-->>EmbeddedPy: Raises RuntimeError (Immediate Crash)
    else Key Valid
        AppConfig-->>EmbeddedPy: Groq client & constants initialized
    end
    EmbeddedPy->>Brain: Initializes System Prompt & loads conversation_history.json
    EmbeddedPy->>User: Displays Terminal Welcome Banner ("Phase 2 Online")
    
    loop Conversation Turn
        User->>EmbeddedPy: Submits input string via input()
        EmbeddedPy->>Router: commands.process(user_input)
        alt Deterministic Command Intercepted
            Router->>Tools: Direct Win32 action (e.g. LockWorkStation)
            Router-->>EmbeddedPy: Synthetic execution confirmation
        else Unmatched Text
            Router-->>Brain: Passes raw query to brain.think()
            Brain->>GroqAPI: Streaming Chat Completion (openai/gpt-oss-120b)
            alt Tool Calls Generated
                GroqAPI-->>Brain: tool_calls JSON payload
                Brain->>Tools: tools.execute_tool(name, args)
                Tools-->>Brain: Tool output string
                Brain->>GroqAPI: Follow-up stream with tool results
            end
            GroqAPI-->>Brain: Streaming response tokens
            Brain-->>EmbeddedPy: Token-by-token terminal flush
            Brain->>Brain: Appends turn & commits conversation_history.json
        end
    end

    User->>EmbeddedPy: Types 'exit' / Ctrl+C
    EmbeddedPy->>Brain: atexit hook fires (_shutdown)
    EmbeddedPy->>User: Prints "My AI shutting down" & exits process
```

### 2.2 Text Processing Pipeline `[CURRENT]`
1. **Input Reception:** `main.py` prompts the user via `input("\n⌨️ You (type here): ")`.
2. **Terminal Directives:** Checks for exit keywords (`exit`, `quit`) or memory wipe directives (`forget`, `/forget`, `clear memory`). If `forget` is triggered, calls `brain.clear_history()`.
3. **Deterministic Command Pre-filtering:** `commands.process()` tests token sets and multi-word keyword phrases against the registered command list. If a command matches (e.g., screenshot, volume adjustment, lock screen, media control), it invokes the corresponding driver directly, returning a confirmation statement.
4. **LLM Context Preparation:** If no deterministic command matches, `brain.think()` is invoked:
   * Acquires thread lock `_history_lock`.
   * Injects real-time situational awareness (date, time, current weather from Open-Meteo, Windows geolocation).
   * Assembles the payload: system prompt + last 20 conversational turns.
5. **Inference & Streaming:** Initiates an HTTP streaming request to Groq using `PRIMARY_MODEL` (`openai/gpt-oss-120b`).
6. **Tool Loop Interception:** If the model emits `tool_calls`, `brain.py` executes each function via `tools.execute_tool()`, builds `tool` message blocks, and initiates a secondary follow-up stream.
7. **Sanitization:** Raw tokens pass through `_sanitize_response()`:
   * Regex removes forbidden AI vendor keywords (`OpenAI`, `ChatGPT`, `Groq`, `Meta`, `Anthropic`).
   * Regex strips CJK character ranges to avoid model multilingual drift.
8. **Persistence:** The final sanitized text is saved to `conversation_history.json`.

### 2.3 Voice Processing Pipeline `[CURRENT]`

```mermaid
flowchart TD
    Mic([Microphone Hardware]) --> |PyAudio 16kHz PCM| Calib{Ambient Noise Calibrated?}
    Calib -- No --> AdNoise[recognizer.adjust_for_ambient_noise] --> SetFloor[Enforce Min Floor 300] --> Calib
    Calib -- Yes --> Listen[recognizer.listen]
    
    Listen --> |Speech End Detected| WavConvert[Extract WAV Bytes]
    WavConvert --> GroqSTT[Groq Whisper API: whisper-large-v3-turbo]
    GroqSTT --> |Transcript Text| CleanTranscript[Strip & Normalize]
    
    CleanTranscript --> KillSwitch{Matches Kill Phrase?}
    KillSwitch -- Yes --> Hangup([Break Loop & Terminate])
    KillSwitch -- No --> CmdFilter{Deterministic Command?}
    
    CmdFilter -- Yes --> ExecCmd[Execute Win32 Driver] --> SynthConfirm[Synthesize Confirmation]
    CmdFilter -- No --> LLMStream[brain.think_stream: openai/gpt-oss-120b]
    
    LLMStream --> SentenceBuffer[Buffer Punctuation Boundary .!?]
    SentenceBuffer --> EdgeTTS[Edge-TTS WebSocket: PrabhatNeural / MadhurNeural]
    
    EdgeTTS --> BaseMP3[Generate Base MP3 in tempfile]
    BaseMP3 --> CheckRVC{RVC GPU Available?}
    
    CheckRVC -- Yes --> RVCFilter[VC.infer_file: gojo.pth + RMVPE] --> PlayWAV[pygame.mixer.music: Final WAV]
    CheckRVC -- No / Fails --> FallbackPlay[pygame.mixer.music: Base MP3]
    
    PlayWAV --> DrainMic[Drain Mic & Raise Energy Threshold]
    FallbackPlay --> DrainMic
    DrainMic --> |Settle 0.6s Delay| Listen
```

* **Echo Prevention Loop:** To break the acoustic feedback loop where the speaker output is re-transcribed by the microphone, `live_call.py` executes `_drain_mic()`. This temporarily triples `recognizer.energy_threshold` (clamped to at least 4000), sleeps 600ms for room reverberation decay, and then restores the calibrated threshold before listening resumes.

---

## 3. AI / MODEL INVENTORY

| Subsystem | Exact Model Name | Provider / Host | Local vs. Cloud | Input Payload | Output Payload | Role in Latency | Cost / Terms | Project Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Primary LLM** | `openai/gpt-oss-120b` | Groq Cloud | Cloud API | Chat context + Tool schemas | Token stream + Tool calls | ~0.60–0.90s TTFT | Commercial API | `[CURRENT]` |
| **Fallback LLM**| `llama-3.1-8b-instant` | Groq Cloud | Cloud API | Chat context | Token stream | ~0.25–0.40s TTFT | Commercial API | `[CURRENT]` |
| **STT Engine** | `whisper-large-v3-turbo` | Groq Cloud | Cloud API | 16kHz WAV byte stream | JSON transcript | ~0.35–0.60s per turn | Commercial API | `[CURRENT]` |
| **TTS (English)**| `en-IN-PrabhatNeural` | Microsoft Edge | Cloud WebSocket| Plaintext English | 24kHz MP3 audio | ~0.20–0.45s chunk | Free / Unofficial | `[CURRENT]` |
| **TTS (Hindi)** | `hi-IN-MadhurNeural` | Microsoft Edge | Cloud WebSocket| Devanagari Hindi | 24kHz MP3 audio | ~0.20–0.45s chunk | Free / Unofficial | `[CURRENT]` |
| **RVC Timbre** | `gojo.pth` (RVC v2) | Local PyTorch | Local (GPU VRAM) | 24kHz Base Audio | Transformed Audio | ~0.80–1.80s per turn | Local Asset (54.92MB) — provenance NOT VERIFIED | `[EXPERIMENTAL]` — **NOT default; requires `RVC_MODEL_NAME=gojo` in .env` |
| **Pitch Estimator**| `rmvpe.pt` | Local PyTorch | Local (GPU VRAM) | Raw Audio Waveform | Pitch Trajectory ($F_0$)| ~0.15–0.30s overhead | Local Asset (172.79MB) — provenance NOT VERIFIED | `[EXPERIMENTAL]`|
| **Embedding** | `hubert_base.pt` | Local PyTorch | Local (GPU VRAM) | Audio Frames | 768-dim Speech Feats | ~0.10–0.25s overhead | Local Asset (22.27MB) — provenance NOT VERIFIED | `[EXPERIMENTAL]`|
| **Feature Index**| `gojo.index` (FAISS) | Local CPU | Local RAM | Speech Embeddings | Nearest Timbre Vectors| <10ms lookup | Local Asset (2.41MB) — provenance NOT VERIFIED | `[EXPERIMENTAL]` — **NOT default** |
| **Reference Audio**| `gojo.wav` | N/A | Local Disk | N/A | N/A | N/A | **NOT a model weight.** WAV audio reference sample (1.43MB). Provenance NOT VERIFIED. | Development asset only |

### 3.1 Model Tradeoff Analysis
* **Groq Primary vs. Fallback:** The source code currently specifies `openai/gpt-oss-120b` in `config.py` line 72. If a rate limit (HTTP 429) occurs, `brain.py` line 653 intercepts the exception and falls back to `llama-3.1-8b-instant`. While `llama-3.1-8b-instant` has significantly lower TTFT (~300ms vs ~800ms), `gpt-oss-120b` provides superior adherence to complex tool schemas and nuanced formatting constraints.
* **Edge-TTS vs. Local Alternatives (Piper):** Edge-TTS provides near-human prosody and native Indian-English / Hindi inflection without consuming local memory or requiring a GPU. However, it relies on undocumented Microsoft internal endpoints that can be rate-limited or blocked without notice. `[PROPOSED]` Transitioning to **Piper TTS** provides 100% offline, deterministic CPU synthesis (<50ms startup, zero network dependencies).

---

## 4. EXTERNAL TECHNOLOGY RESEARCH

### 4.1 Groq Cloud Platform & LPU Inference
* **What It Does:** Groq provides cloud inference powered by Language Processing Units (LPUs)—specialized tensor streaming architectures designed for sequential compute with ultra-high memory bandwidth.
* **Current Usage:** Powers all primary reasoning (`openai/gpt-oss-120b`), rate-limit fallback (`llama-3.1-8b-instant`), and audio transcription (`whisper-large-v3-turbo`).
* **Technical Limitations:** Hard token-per-minute (TPM) and request-per-minute (RPM) rate limits on free and lower-tier accounts. Cloud outage results in total assistant incapacitation.
* **Security & Licensing:** Proprietary cloud infrastructure. Transmits prompts and microphone recordings to Groq data centers.
* **Reference:** [Groq Official Documentation](https://console.groq.com/docs/overview)

### 4.2 Python Windows Embedded Distribution
* **What It Does:** A minimal, sandboxed release of the CPython interpreter packaged as a zip archive, designed for embedding within native Windows applications.
* **Current Usage:** Packaged within `build\Antigravity\runtime` and deployed via Inno Setup into `AppData\Local\Programs\Antigravity\runtime`. It isolates Antigravity completely from any system-wide Python installation.
* **Critical Configuration Requirements:** By default, embedded Python disables `site-packages` and standard site imports via a `python310._pth` file. Antigravity explicitly customizes `python310._pth` to include `.` and `site-packages`, with `import site` enabled to load third-party wheels.
* **Reference:** [Python Windows Embedded Distribution Documentation](https://docs.python.org/3/using/windows.html#embedded-distribution)

### 4.3 Inno Setup
* **What It Does:** Open-source Windows installer compiler supporting modern wizard interfaces, desktop shortcuts, registry entries, and silent uninstallation.
* **Current Usage:** `installer.iss` compiles the staged `build\Antigravity` directory into `dist\Antigravity-Setup.exe` with `lzma2/max` solid compression.
* **Licensing:** Modified BSD license (free for commercial and personal use).
* **Reference:** [Inno Setup Official Repository](https://github.com/jrsoftware/innosetup)

### 4.4 Microsoft Edge-TTS
* **What It Does:** A Python library interacting with Microsoft Edge's browser Read Aloud service via WebSocket endpoints.
* **Current Usage:** Used in `mouth.py` for cloud-based English (`en-IN-PrabhatNeural`) and Hindi (`hi-IN-MadhurNeural`) synthesis.
* **Limitations:** Unofficial reverse-engineered protocol. Subject to network latency jitter, connection drops, and abrupt API throttling.
* **Reference:** [rany2/edge-tts GitHub Repository](https://github.com/rany2/edge-tts)

### 4.5 Retrieval-Based Voice Conversion (RVC v2)
* **What It Does:** A deep-learning voice conversion framework utilizing HuBERT speech feature extraction, RMVPE robust pitch tracking, and FAISS vector retrieval to convert a source voice into a target speaker's timbre.
* **Current Usage:** `[EXPERIMENTAL]` Supported in `mouth.py` via `rvc-python`. Lazy-loaded on demand if CUDA is detected.
* **Limitations:** Requires PyTorch with CUDA support, driving development environment size to 7.10 GB. Consumes 2.5–4.0 GB GPU VRAM. Highly prone to installation failures on Windows due to `fairseq` and C++ compilation issues.
* **Reference:** [RVC-Project GitHub Repository](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI)

### 4.6 openWakeWord
* **What It Does:** An open-source, lightweight audio phrase spotting library based on ONNX Runtime, designed to detect custom wake words on low-power edge devices and CPUs.
* **Relevance to Antigravity:** `[RESEARCH]` Prime candidate for the future hands-free wake-word engine. Consumes <2% CPU on modern x86 systems.
* **Custom Training Pipeline:** Custom models can be generated using synthetic TTS samples (thousands of variations generated via Piper/Kokoro with acoustic room impulse responses and background noise injection).
* **Licensing:** Apache 2.0.
* **Reference:** [dscripka/openWakeWord GitHub Repository](https://github.com/dscripka/openWakeWord)

### 4.7 Picovoice Porcupine
* **What It Does:** Commercial-grade, ultra-low-latency wake-word engine running entirely on-device with zero cloud dependencies.
* **Relevance to Antigravity:** `[RESEARCH]` Alternative wake-word option offering instant web-based training via the Picovoice Console.
* **Tradeoffs:** Proprietary license. Free tier requires an internet connection at startup to validate API keys and enforces monthly user quotas, conflicting with pure local-first principles.
* **Reference:** [Picovoice Porcupine Documentation](https://picovoice.ai/docs/porcupine/)

### 4.8 Piper Local Neural TTS
* **What It Does:** Fast, local neural text-to-speech engine running VITS models optimized with ONNX Runtime.
* **Relevance to Antigravity:** `[RESEARCH]` Enables completely offline, real-time speech synthesis on standard CPUs without GPU dependencies.
* **Licensing:** MIT License.
* **Reference:** [rhasspy/piper GitHub Repository](https://github.com/rhasspy/piper)

### 4.9 Windows Data Protection API (DPAPI)
* **What It Does:** Win32 cryptographic subsystem (`CryptProtectData` / `CryptUnprotectData`) that encrypts data using keys tied to the current Windows user's logon credentials.
* **Relevance to Antigravity:** `[PROPOSED]` The required solution to secure `GROQ_API_KEY` and user profile secrets on disk, eliminating plaintext `.env` storage.
* **Reference:** [Microsoft DPAPI Documentation](https://learn.microsoft.com/en-us/windows/win32/seccrypto/c-c-code-example-using-cryptprotectdata)

---

## 5. GITHUB COMPETITOR & PEER RESEARCH

```mermaid
quadrantChart
    title Assistant Posture Matrix: Local Privacy vs. Desktop Control
    x-axis Low Desktop Integration --> Deep Win32 Automation
    y-axis Cloud Dependent --> 100% Local / Offline
    quadrant-1 Antigravity Proposed End-State
    quadrant-2 Pure Local Chatbots
    quadrant-3 Basic Cloud Wrappers
    quadrant-4 Antigravity Current Architecture
    "Open.Jarvis (dmrr35)": [0.65, 0.55]
    "Antigravity (Current)": [0.85, 0.35]
    "kymaman/jarvis": [0.45, 0.20]
    "OpenJarvis Framework": [0.30, 0.75]
    "Linux Jarvis (Pravin)": [0.55, 0.60]
```

### 5.1 Deep Competitor Breakdown

#### 5.1.1 Open.Jarvis (`dmrr35/Open.Jarvis`)
* **Architecture:** Python/Electron hybrid designed specifically for Windows desktops.
* **Capabilities:** Local command routing, Groq/Gemini LLM switching, Spotify API hooks, cyber-themed desktop UI overlay.
* **Comparison with Antigravity:**
  * *Features Antigravity Lacks:* Electron GUI frontend with dynamic visual feedback; built-in Spotify developer API integration.
  * *Features Antigravity Has:* Native embedded Python runtime distribution (no system Python required); decoupled tiered dependencies; native Inno Setup Windows installer; RVC voice conversion fallback architecture.

#### 5.1.2 OpenJarvis (`open-jarvis/OpenJarvis`)
* **Architecture:** Cross-platform research framework focusing on personal agents running on constrained local hardware.
* **Capabilities:** Energy and compute budgeting, local model execution via llama.cpp/Ollama, multi-device agent orchestration.
* **Comparison with Antigravity:**
  * *Features Antigravity Lacks:* Formal hardware compute budgeting; local llama.cpp orchestration out-of-the-box.
  * *Features Antigravity Has:* Deep Windows Win32 API bindings (Virtual Keys, process kill, LockWorkStation, UWP app resolution); single-turn streaming TTS voice pipeline.

#### 5.1.3 Classic Desktop Voice Assistants (e.g., `kymaman/jarvis`, community clones)
* **Architecture:** Monolithic Python scripts using `pyttsx3` and `speech_recognition` with Google Speech API.
* **Limitations:** No sandboxed runtimes; blocking audio playback; no streaming LLM support; fragile hardcoded string matching.
* **Comparison with Antigravity:** Antigravity is vastly superior in concurrency (threading timers, background `yt-dlp`), streaming latency (<800ms TTFT), voice quality, and packaging isolation.

---

## 6. CURRENT ANTIGRAVITY DIFFERENTIATORS

### 6.1 Currently Operational Differentiators `[CURRENT]`
1. **Tiered Dependency Architecture:** Decouples core desktop automation (~178 MB) from bloated PyTorch/CUDA libraries (~7.10 GB), enabling lightweight deployment without forcing a 7 GB download on users lacking high-end GPUs.
2. **True Embedded Runtime Isolation:** Packages the official CPython 3.10.11 embedded runtime directly within the installer. Operates reliably on virgin Windows machines with zero Python pre-installed and zero PATH pollution.
3. **Graceful Multi-Tier Voice Fallback:** The voice engine automatically cascades: High-Quality RVC Neural Clone $\rightarrow$ Base Cloud Neural Edge-TTS $\rightarrow$ Text Logging. A GPU failure or missing weight file never crashes the application.
4. **Native Win32 Subsystem Control:** Directly interfaces with `ctypes.windll.user32` to control foreground windows, media keys, workstation locking, and UWP app resolution without clunky third-party wrappers.
5. **Configurable Identity Baseline:** Cleanly decoupled architecture where the assistant identity defaults to `None`, dynamically adopting any user-configured name (`ASSISTANT_NAME`), title, and lore without falling back to hardcoded character personas.
6. **Bilingual Script Intelligence:** Automatically inspects Unicode character ranges to switch Edge-TTS neural models between English (`en-IN-PrabhatNeural`) and Devanagari Hindi (`hi-IN-MadhurNeural`).

### 6.2 Potential Future Differentiators `[PROPOSED]`
1. **Per-User On-Device Wake-Word Synthesis:** Generating unique local ONNX wake-word models on-the-fly during user onboarding using local TTS sample generation.
2. **Local Zero-Shot Voice Mimicry:** Replacing cumbersome RVC PyTorch pipelines with lightweight ONNX-based zero-shot voice conversion models.
3. **Tiered Security Permission Engine:** Real-time risk grading of tool calls requiring explicit terminal or toast confirmation before executing potentially destructive actions.

---

## 7. COMPLETE SECURITY AUDIT

```mermaid
flowchart LR
    subgraph Current_Flow ["Current Security Flow (Permissive)"]
        LLM1[LLM / Intent] -->|Unchecked| Tool1[tools.py]
        Tool1 -->|Executes Directly| OS1[Windows OS / Win32]
    end

    subgraph Proposed_Flow ["Proposed Security Engine (Gated)"]
        LLM2[LLM / Intent] --> RiskEval{Risk / Permission Engine}
        RiskEval -->|LOW: Read Clipboard, Volume| Tool2[tools.py]
        RiskEval -->|MEDIUM: Open App, Download| ToastPrompt[Windows Toast / CLI Prompt]
        RiskEval -->|HIGH: Force Kill, Lock PC, Alt+F4| ExplicitAuth[User Explicit Confirmation]
        ToastPrompt -->|Approved| Tool2
        ExplicitAuth -->|Approved| Tool2
        ToastPrompt -->|Rejected| Abort[Operation Blocked]
        ExplicitAuth -->|Rejected| Abort
        Tool2 --> OS2[Windows OS / Win32]
    end
```

### 7.1 Vulnerability Matrix

| Vulnerability Vector | Severity | Current Implementation `[CURRENT]` | Exploit Scenario | Recommended Architecture `[PROPOSED]` |
| :--- | :--- | :--- | :--- | :--- |
| **Plaintext API Key Storage** | **CRITICAL → RESOLVED** | `[CURRENT]` Key stored in DPAPI-encrypted `%APPDATA%\\Antigravity\\credentials.bin`. Development `.env` fallback retained for dev workflow. | Any local process or malicious script can read a plaintext `.env` key. DPAPI blob is user-scoped and unreadable by other users/processes. | Windows DPAPI (`CryptProtectData`) — **Implemented in `credential_store.py`**. |
| **Unrestricted `taskkill` Execution** | **HIGH** | `app_controls.force_kill_app` invokes `taskkill /F /IM <target>.exe /T`. | Prompt injection causes LLM to terminate critical user software (e.g., unsaved CAD, browser). | Implement a **Risk Engine** gating `force_kill_app` with explicit user confirmation. |
| **Unbounded Screen Scraping** | **MEDIUM** | `screen_utils.take_screenshot` captures full desktop display to PNG. | Malicious prompt causes assistant to snap and leak sensitive documents or credentials. | Require user approval or visual watermark notification during capture. |
| **Arbitrary Downloader Execution** | **MEDIUM** | `downloader.download` fetches any URL via `yt-dlp`. | Attacker provides URL serving malicious executable or exhausting disk space. | Restrict downloads to approved domains (YouTube, Soundcloud); enforce MIME type validation. |
| **Clipboard Snooping** | **LOW** | `commands.py` / `tools.py` reads system clipboard silently. | LLM logs or exposes password manager contents copied to clipboard. | Clear clipboard buffer after reading; prompt user if clipboard contains credential tokens. |
| **Self-Termination Attacks** | **LOW** | `app_controls.py` contains hardcoded protected string blacklist. | Successfully mitigates self-kill attacks (`antigravity`, `python`, `assistant`, `my ai`). | Maintain protected list and dynamically append current executable PID. |

---

## 8. PRIVACY & DATA FLOW

| Data Category | Origin | Transmission Path | Storage Location | Persistence Lifespan | Privacy Risk | Target Security Posture `[PROPOSED]` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **User Text Input** | Keyboard / CLI | Local $\rightarrow$ Groq Cloud | Local `conversation_history.json` | Indefinite (until `forget`) | Moderate (Cloud transit) | Local history encryption via DPAPI; zero retention flags. |
| **Voice Audio** | Microphone | Local $\rightarrow$ Groq Cloud (Whisper) | Ephemeral RAM byte stream | Destroyed post-transcription | High (Voice biometric transit)| Local on-device Whisper (e.g. `faster-whisper` / ONNX). |
| **Audio Transcripts**| Groq STT | Groq Cloud $\rightarrow$ Local Engine | `conversation_history.json` | Indefinite | Moderate (Logged to disk) | Periodic automated retention pruning. |
| **System Prompts** | Local Python | Local $\rightarrow$ Groq Cloud | In-memory | Session only | Low (Internal metadata) | Scrub user identity identifiers before transmission. |
| **Desktop Screenshots**| Display Buffer| Local Desktop Buffer | `Pictures\Screenshots\*.png` | Indefinite (User disk) | High (Visual data leaks) | Auto-delete temporary inspection captures after 24h. |
| **Clipboard Data** | Windows OS | Local $\rightarrow$ Groq Cloud | Local Memory / Logs | Ephemeral | High (Exposes credentials) | Never persist clipboard content into long-term history. |
| **Model Weights** | Disk Checkpoint| Local Disk $\rightarrow$ GPU VRAM | Local `models\` directory | Permanent | Low (Proprietary asset)| Decouple weights into optional user-downloaded packs. |
| **Diagnostic Logs** | App Runtime | Local Disk | `antigravity.log` | Appends indefinitely | Moderate (May capture tokens)| Redact keys and regex-match tokens before writing. |

---

## 9. VOICE SYSTEM DEEP ANALYSIS

### 9.1 The Voice Loop Bottleneck Chain
The end-to-end voice loop in `live_call.py` currently exhibits an aggregate latency of **1.80s to 3.80s**:

$$\text{Total Voice Latency} = T_{\text{capture}} + T_{\text{STT}} + T_{\text{LLM\_TTFT}} + T_{\text{TTS\_chunk}} + T_{\text{RVC\_infer}} + T_{\text{playback}}$$

1. **Speech Boundary Latency ($T_{\text{capture}} \approx 0.60\text{s}$):** `speech_recognition` relies on energy threshold decay and `pause_threshold = 2.0`. The user must pause speaking for up to 1–2 seconds before the audio buffer is dispatched.
2. **Cloud STT Latency ($T_{\text{STT}} \approx 0.40\text{s}$):** Compressing raw PCM into WAV, uploading to Groq, executing `whisper-large-v3-turbo`, and returning text.
3. **LLM Time-to-First-Token ($T_{\text{LLM\_TTFT}} \approx 0.70\text{s}$):** Groq LPU processing and context pre-fill.
4. **TTS Synthesis Latency ($T_{\text{TTS\_chunk}} \approx 0.35\text{s}$):** Edge-TTS WebSocket handshake and audio frame buffering.
5. **RVC Conversion Latency ($T_{\text{RVC\_infer}} \approx 1.20\text{s}$, when active):** Extracting HuBERT features, estimating pitch via RMVPE, querying FAISS index, and synthesizing waveform via PyTorch.

### 9.2 Critical Failure Modes & Proposed Solutions

```mermaid
graph TD
    subgraph Known_Failures ["Current Voice Subsystem Deficiencies"]
        F1["Acoustic Self-Echo / Speaker Bleed"]
        F2["Background Chatter False Activations"]
        F3["Language Hallucination (Urdu vs. Hindi)"]
        F4["High Latency on Conversational Turns"]
    end

    subgraph Architectural_Remedies ["Engineered Remedies [PROPOSED]"]
        R1["Hardware Echo Cancellation (WebRTC AEC)"]
        R2["Silero VAD + OpenWakeWord Engine"]
        R3["Whisper Language Hints (language='en')"]
        R4["Sentence-Pipelined Streaming TTS (Piper)"]
    end

    F1 --> R1
    F2 --> R2
    F3 --> R3
    F4 --> R4
```

1. **Acoustic Self-Echo:** `_drain_mic()` in `live_call.py` artificially sleeps for 600ms to allow room audio to decay. While functional, it slows interaction speed. `[PROPOSED]` Integrate **WebRTC Acoustic Echo Cancellation (AEC)** via `pywebrtcvad` / WebRTC APM.
2. **False Ambient Activations:** `speech_recognition.adjust_for_ambient_noise` uses basic volume energy. It cannot differentiate human speech from keyboard clatter or background TV. `[PROPOSED]` Integrate **Silero VAD**, an ultra-fast on-device neural voice activity detector (<1ms inference).
3. **Language Code Switching:** When users speak English with an Indian accent or mix Hindi phrases, Whisper occasionally transcribes into Urdu script rather than Devanagari or Latin text. `[PROPOSED]` Explicitly set language parameters or normalize output via script detection filters.

---

## 10. FUTURE USER PROFILE SYSTEM `[PLANNED]`

### 10.1 Decoupling Personas, Users, and System Metadata
Antigravity must cleanly distinguish between:
* **User Identity:** The human operating the PC (`user_name`, `language`, `accent`).
* **Assistant Identity:** The name, title, and behavioral parameters assigned to the assistant (`assistant_name`, `assistant_title`, `assistant_lore`).
* **Trigger Mechanics:** How the assistant is invoked (`wake_phrase`, `keyboard_shortcut`).
* **Voice Profile:** The audio persona (`voice_provider`, `voice_model_id`, `pitch_shift`).

### 10.2 Proposed SQLite Relational Schema `[PROPOSED]`

```sql
-- Core User Profile Table
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id TEXT PRIMARY KEY,
    user_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Configurable Assistant Identity Table
CREATE TABLE IF NOT EXISTS assistant_identities (
    identity_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    assistant_name TEXT,                  -- NULL = unconfigured
    assistant_title TEXT,
    assistant_lore TEXT,
    is_active INTEGER DEFAULT 1,
    FOREIGN KEY(user_id) REFERENCES user_profiles(user_id)
);

-- Voice & Interaction Configuration Table
CREATE TABLE IF NOT EXISTS voice_configurations (
    config_id TEXT PRIMARY KEY,
    identity_id TEXT NOT NULL,
    wake_phrase TEXT DEFAULT 'Hey Assistant',
    voice_engine TEXT DEFAULT 'edge-tts', -- 'edge-tts', 'piper', 'rvc'
    voice_id TEXT DEFAULT 'en-IN-PrabhatNeural',
    rvc_model_name TEXT,
    pitch_adjustment REAL DEFAULT 0.0,
    FOREIGN KEY(identity_id) REFERENCES assistant_identities(identity_id)
);
```

---

## 11. WAKE WORD RESEARCH

### 11.1 Comparative Engine Evaluation

| Dimension | openWakeWord `[RESEARCH]` | Picovoice Porcupine `[RESEARCH]` | Local Keyword Spotting (Whisper Tiny) `[RESEARCH]` |
| :--- | :--- | :--- | :--- |
| **Licensing** | Apache 2.0 (100% Free Open Source) | Proprietary (Free tier requires monthly validation)| Open Source (MIT) |
| **Offline Posture** | 100% Offline | Requires internet handshake for API key | 100% Offline |
| **CPU Utilization** | ~1.5%–2.5% on modern x86 Core | <1.0% on modern x86 Core | ~12%–25% (Too heavy for background loop) |
| **RAM Footprint** | ~35 MB (ONNX Runtime) | ~15 MB | ~250 MB |
| **Custom Word Support**| Yes (Requires synthetic TTS training pipeline)| Yes (Instant export via web console) | Yes (Any word, high false-positive rate) |
| **False Positive Rate**| Very Low (with Verifier Models) | Extremely Low | High without acoustic constraints |

### 11.2 Custom Wake-Word Engineering Feasibility
Arbitrary text entered into a text field **cannot instantly become an accurate neural wake-word detector without an acoustic model**.
* **The openWakeWord Approach:** A user specifies a name (e.g., "Hey Nova"). A background worker runs a local TTS generator (such as Piper) to synthesize 5,000 diverse audio pronunciations with varying speeds, pitches, and room impulse responses, and trains a lightweight classification head in ~5 minutes on CPU/GPU.
* **The Acoustic Phoneme Approach:** Decomposing words into CMU Pronouncing Dictionary phonemes and matching phoneme probabilities from a small streaming acoustic model.

---

## 12. PERSONAL VOICE RESEARCH

```mermaid
graph LR
    subgraph Tiers ["Voice Personalization Tiers"]
        T1["Tier 1: Pre-Trained Neural Voice Selection (Edge-TTS / Piper)"]
        T2["Tier 2: Zero-Shot Audio Prompt Cloning (XTTS / CosyVoice)"]
        T3["Tier 3: Retrieval-Based Voice Conversion (RVC v2 PyTorch)"]
    end
    
    T1 -->|No training, zero VRAM, low latency| ProductionReady[Immediate Deployment]
    T2 -->|Requires 5s reference audio, ~4GB VRAM| MediumLatency[Future Onboarding]
    T3 -->|Requires full training or pre-baked weights, high VRAM| EnthusiastGPU[Optional Neural Pack]
```

### 12.1 Taxonomy of Voice Personalization
1. **Voice Selection:** Selecting from a curated library of pre-rendered neural voice checkpoints (e.g., Piper ONNX models or Edge-TTS catalog). **Zero training required.**
2. **Zero-Shot Voice Cloning:** Feeding a 5-second clean audio sample of a target speaker directly into a neural TTS model (e.g., XTTS-v2, CosyVoice, F5-TTS) as a speaker embedding prompt.
3. **Voice Conversion (RVC):** Taking arbitrary base synthesized audio and modifying the spectral envelope and pitch trajectory to match a target speaker checkpoint.

---

## 13. PERFORMANCE BENCHMARKS & METRICS

### 13.1 Empirical Measurements (Live Desktop Telemetry)
*Measurements conducted on an Intel i7-13700H, 32GB RAM, NVIDIA RTX 4060 Laptop GPU, Windows 11 Home 64-bit.*

| Pipeline Stage | Measurement | Method / Instrument | Evaluation Notes |
| :--- | :--- | :--- | :--- |
| **LLM Time to First Token (TTFT)** | **0.69s – 0.98s** | Stopwatch timer in `brain.py` | Cloud Groq `openai/gpt-oss-120b` |
| **Total LLM Response Duration** | **0.74s – 1.58s** | Stopwatch timer in `brain.py` | Concise responses (1–2 sentences) |
| **Unit Test Suite Execution** | **1.66s** | `python -m pytest tests/ -v` | 45/45 tests passing |
| **Installer Compilation Duration**| **79.11s** | Inno Setup `ISCC.exe` | LZMA2/max solid compression |
| **Installer Execution / Extraction**| **~12.4s** | Inno Setup Silent Installer | Decompressing 3,860 files (169 MB) |
| **Memory Footprint (Text Mode)** | **~52 MB** | Windows Task Manager (Working Set) | `runtime\python.exe` running `main.py` |
| **Memory Footprint (Live Call Mode)**| **~118 MB** | Windows Task Manager (Working Set) | PyAudio + Pygame + SpeechRecognition |
| **Memory Footprint (RVC Active)** | **~2.85 GB VRAM** | `nvidia-smi` Dedicated Memory | PyTorch CUDA + HuBERT + RMVPE |
| **Cold Startup Time (Text Mode)** | **~0.42s** | Launcher batch execution to prompt | Reading `.env` and initializing Groq client |
| **STT Latency (Groq Whisper)** | NOT MEASURED | Requires isolated acoustic test fixture| Estimated ~350–500ms |
| **Edge-TTS Synthesis Latency** | NOT MEASURED | Network WebSocket variable | Estimated ~200–400ms per sentence |

---

## 14. DEPENDENCY FORENSICS

### 14.1 Filesystem Footprint Audit (Verified September 16, 2026)

```mermaid
pie title Project Antigravity Filesystem Distribution
    "Development Venv (zoro_env310)" : 7096.77
    "Production Staged Venv (production_env)" : 178.43
    "Embedded Runtime (build/.../runtime)" : 163.55
    "Model Checkpoint Assets" : 253.82
    "Compiled Installer (Antigravity-Setup.exe)" : 56.89
```

* **Development Environment (`zoro_env310`):** **7,096.77 MB** across 39,451 files. Dominated by `torch` (CUDA 12.1 runtime libraries, `cudnn`, `cublas`, `nvrtc` totaling over 4.8 GB), `rvc-python`, `scipy`, and development tools.
* **Production Environment (`production_env`):** **178.43 MB** across 6,996 files. Stripped of all PyTorch, CUDA, and RVC dependencies. Contains strictly the headless core and standard voice wheels (`groq`, `edge-tts`, `pygame`, `pyautogui`, `pyaudio`, `SpeechRecognition`, `winsdk`, `yt-dlp`).
* **Embedded Staged Runtime (`build\Antigravity\runtime`):** **163.55 MB** across 3,825 files. Official Python 3.10.11 embedded runtime with pre-configured site-packages.
* **Neural Model Checkpoints:** **253.82 MB** across 5 files:
  * `rmvpe.pt`: 172.79 MB (neural model — RMVPE pitch estimator)
  * `gojo.pth`: 54.92 MB (neural model — RVC v2 timbre checkpoint)
  * `hubert_base.pt`: 22.27 MB (neural model — HuBERT speech feature extractor)
  * `gojo.index`: 2.41 MB (FAISS index — timbre retrieval vectors)
  * `gojo.wav`: 1.43 MB (**NOT a model weight.** WAV audio reference sample used during RVC training. Dev asset only.)

---

## 15. DEPLOYMENT ARCHITECTURE

### 15.1 Inno Setup Pipeline (`installer.iss`) `[CURRENT]`
The standalone installer packages the staged runtime (`build\Antigravity`) into a self-contained setup wizard:
1. **Target Installation Directory:** Installs to `{autopf}\Antigravity`, resolving to `C:\Users\<user>\AppData\Local\Programs\Antigravity` for standard users without requiring UAC administrator elevation.
2. **Shortcuts:** Generates Start Menu entries for Text Mode (`Antigravity.bat`), Voice Mode (`Antigravity_Voice.bat`), and Uninstallation (`unins000.exe`), with an optional Desktop shortcut.
3. **Embedded Execution:** All shortcuts launch `runtime\python.exe` passing the appropriate application entry point (`app\main.py` or `app\live_call.py`).
4. **Clean Uninstallation:** `[UninstallDelete]` removes dynamic user data (`logs\`, `data\conversation_history.json`, `__pycache__`), achieving a 100% zero-orphan uninstall verified in UAT.

### 15.2 First-Run API Key Onboarding `[CURRENT]`
* **Previous Defect (Resolved):** Launching without a `.env` caused `config.py` to raise `RuntimeError: GROQ_API_KEY not found`. Terminal window opened and closed in <500ms with zero user feedback.
* **Current Implementation:** On first launch without a configured key:
  1. `config.py` checks `%APPDATA%\\Antigravity\\credentials.bin` (DPAPI-encrypted store).
  2. If missing, `credential_store.prompt_for_api_key()` displays a user-friendly CLI setup screen with instructions to obtain a Groq key.
  3. User pastes their key. Basic format validation (`gsk_` prefix, 50+ chars) is applied.
  4. `credential_store.save_api_key()` encrypts and persists the key using `CryptProtectData` (user-scoped).
  5. On all subsequent launches, the key is loaded silently from the encrypted store.
* **Development workflow:** If `GROQ_API_KEY` is present in `.env` or the environment, it takes priority and the DPAPI store is not consulted. Developer experience is unchanged.

---

## 16. TESTING & QUALITY ASSURANCE

### 16.1 Current Test Matrix `[CURRENT]`
* **Unit Test Suite:** 45/45 tests passing (`python -m pytest tests/ -v`) in ~1.66s:
  * `test_app_controls.py`: Fuzzy app matching, protected process blocking, Alt+F4 window termination safeguards, PID validation.
  * `test_commands.py`: Regex triggers, lock screen scheduling, media playback, clipboard reading, download URL routing.
  * `test_credential_store.py`: DPAPI save/load round-trip, missing-file returns None, corrupt blob returns None, delete clears file.
  * `test_mouth.py`: Slang pronunciation normalization, bilingual voice routing (Hindi vs. English).
  * `test_sanitizer.py`: Stripping AI vendor branding (OpenAI, ChatGPT, Groq), stripping CJK unicode glyphs, Punjabi/Hindi script preservation.
  * `test_tools.py`: OpenAI/Groq function calling JSON schema validation, tool execution dispatcher, unknown tool rejection.
* **Linting & Code Quality:** `ruff check --exclude zoro_env310,production_env,build .` passes with **zero warnings / zero errors**.
* **Dynamic Stress Testing:** `stress_test.py` generates 100 randomized multi-domain edge-case queries to audit crash resistance and TTFT metrics.

### 16.2 Missing Test Coverage Areas `[PROPOSED]`
1. **Acoustic / Voice Regression Tests:** Automated test harness feeding synthetic WAVs into `ears.listen()` to benchmark Word Error Rate (WER).
2. **Prompt Injection & Tool Security Tests:** Testing adversarial LLM prompts attempting to break through blacklist filters to execute `force_kill_app("explorer")`.
3. **Network Resilience Tests:** Mocking socket dropouts and HTTP 500/429 errors from Groq and Edge-TTS to verify graceful degradation.
4. **Installer Upgrade Tests:** Validating data retention in `data\conversation_history.json` when upgrading from v1.0.0 to v1.0.1.

---

## 17. TECHNICAL DEBT AUDIT

### Critical Priority
* **~~Plaintext API Key Storage~~** `[RESOLVED]` Migrated to Windows DPAPI via `credential_store.py`. Encrypted blob stored in `%APPDATA%\\Antigravity\\credentials.bin`. `.env` retained as dev-only fallback.
* **~~Missing First-Run Wizard~~** `[RESOLVED]` `credential_store.prompt_for_api_key()` provides an interactive CLI setup on first launch. Application no longer crashes on missing key.

### High Priority
* **Acoustic Self-Echo Vulnerability:** Reliance on hardcoded `time.sleep(0.6)` in `live_call.py` instead of true digital echo cancellation.
* **Reverse-Engineered TTS Dependency:** Edge-TTS relies on unofficial endpoints subject to abrupt blocking.

### Medium Priority
* **Monolithic `brain.py`:** Contains LLM streaming, conversation persistence, prompt generation, tool dispatching, and sanitization in a single 711-line file.
* **Hardcoded Window Blacklist:** App control safeguards rely on hardcoded strings (`"antigravity"`, `"python"`, `"assistant"`, `"my ai"`) rather than inspecting system process hierarchies and parent PIDs.

### Low Priority
* **Fairseq Dataclass Patches:** Requirement for `fix_fairseq.py` monkey-patching in Python 3.10 environments for RVC.

---

## 18. ENGINEERING ROADMAP

```mermaid
gantt
    title Project Antigravity Strategic Engineering Roadmap
    dateFormat  YYYY-MM
    section Phase 1: Hardening
    First-Run Key Onboarding & DPAPI   :done,    des1, 2026-09, 2026-10
    Identity-Neutral Baseline Complete  :done,    des2, 2026-09, 2026-09
    Risk & Permission Engine            :active,  des3, 2026-10, 2026-11
    section Phase 2: Profiles & Voice
    SQLite User Profile Architecture    :         des4, 2026-11, 2026-12
    openWakeWord Integration            :         des5, 2026-12, 2027-01
    Piper Local Offline TTS Engine      :         des6, 2027-01, 2027-02
    section Phase 3: Platform Maturity
    Modern Desktop GUI Frontend         :         des7, 2027-02, 2027-04
    Plugin Architecture & Auto-Updater  :         des8, 2027-04, 2027-06
```

---

## 19. "WHAT NOT TO BUILD" (ANTI-BLOAT MANIFESTO)

To ensure Antigravity remains fast, maintainable, and secure, the following architectural distractions are explicitly banned from the roadmap:
1. **Unnecessary Cloud Database Backends:** Do NOT integrate Supabase, Firebase, or MongoDB for user configuration. Antigravity is a local desktop application. SQLite with local DPAPI encryption is superior in latency, privacy, and operational cost.
2. **Gigantic Local LLMs by Default:** Do NOT bundle 70B parameter quantized LLMs requiring 40 GB of RAM. Cloud LPU inference via Groq delivers sub-800ms TTFT; low-end local hardware cannot match this experience.
3. **Autonomous Desktop Computer Use (Full VLM Click Agents):** Do NOT implement unconstrained computer-vision mouse clicking models (e.g., Anthropic Computer Use) without rigid permission boundaries. Executing Win32 API calls via structured tool schemas is 100x faster, deterministic, and safer.
4. **Overcomplicated Microservices Architecture:** Do NOT decompose Antigravity into Docker containers or gRPC microservices. It runs on a single user machine. Threaded in-process Python modules provide lower latency and zero orchestration overhead.

---

## 20. PROPOSED FUTURE ARCHITECTURE `[PROPOSED]`

```mermaid
graph TD
    subgraph User_Space ["User & Environment"]
        User([User]) <--> AudioDevice[Microphone / Speakers]
        User <--> GUI[Modern Desktop GUI / System Tray]
    end

    subgraph Sensory_Layer ["Sensory Processing Layer"]
        AudioDevice --> VAD[Silero VAD Engine]
        VAD --> WakeWord[openWakeWord Engine]
        WakeWord --> STT[Local faster-whisper / Groq Whisper]
    end

    subgraph Core_Runtime ["Antigravity Core Application Engine"]
        STT --> Router[Intent Parser & Router]
        GUI --> Router
        Router --> ProfileEngine[(SQLite Profile & Memory Engine)]
        Router --> LLMEngine[LLM Orchestration: Groq Cloud / Local fallback]
        LLMEngine <--> Tools[Structured Tool Specs]
        Tools --> RiskGate{Risk & Permission Engine}
    end

    subgraph OS_Layer ["Windows Subsystem & Win32 Layer"]
        RiskGate -->|Approved| Win32Drivers[Win32 API: Windows, Media, Process Control]
        RiskGate -->|Blocked| SecurityLog[Audit & Security Log]
        Win32Drivers --> WindowsOS[Windows 10 / 11 Kernel]
    end

    subgraph Synthesis_Layer ["Speech Synthesis Output"]
        LLMEngine --> TTSEngine[Piper Local TTS / Edge-TTS]
        TTSEngine --> AudioDevice
    end
```

---

## 21. RESEARCH CRITIQUE PROMPTS FOR EXTERNAL AIs

When submitting this dossier to external AI models (e.g., Claude 3.5 Sonnet, GPT-4o, Gemini 1.5 Pro) for technical peer review, utilize the following targeted critique prompts:
1. *"Review Section 7 (Security Audit) and Section 20 (Future Architecture). Where are the race conditions or privilege escalation risks in allowing an LLM tool loop to execute Win32 API calls via ctypes?"*
2. *"Evaluate Section 9 (Voice Pipeline). What are the exact tradeoffs between integrating WebRTC AEC vs. relying on directional beamforming microphone arrays on Windows 11?"*
3. *"Critique Section 11 (Wake Word Research). What failure modes exist in training synthetic openWakeWord models via Piper TTS samples, and how can false trigger rates be minimized in real-world noisy environments?"*
4. *"Examine Section 14 (Dependency Forensics). How would you package a zero-shot local voice cloning engine without introducing a 4GB+ PyTorch CUDA dependency into the installer?"*

---

## 22. CITATIONS & PRIMARY TECHNICAL SOURCES

1. **Python Software Foundation:** *Python Windows Embedded Distribution Documentation*. [https://docs.python.org/3/using/windows.html#embedded-distribution](https://docs.python.org/3/using/windows.html#embedded-distribution)
2. **Groq Technologies:** *Groq Cloud LPU API Documentation & Tool Calling Guide*. [https://console.groq.com/docs/overview](https://console.groq.com/docs/overview)
3. **JRSoftware:** *Inno Setup Official Compiler & Documentation*. [https://github.com/jrsoftware/innosetup](https://github.com/jrsoftware/innosetup)
4. **David Scripka:** *openWakeWord: Extensible and Open-Source Wake Word Detection Engine*. [https://github.com/dscripka/openWakeWord](https://github.com/dscripka/openWakeWord)
5. **Rhasspy:** *Piper: Fast, Local Neural Text-to-Speech System*. [https://github.com/rhasspy/piper](https://github.com/rhasspy/piper)
6. **RVC Project:** *Retrieval-based Voice Conversion WebUI & Modules*. [https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI)
7. **Microsoft Corporation:** *Windows Data Protection API (DPAPI) Technical Reference*. [https://learn.microsoft.com/en-us/windows/win32/seccrypto/c-c-code-example-using-cryptprotectdata](https://learn.microsoft.com/en-us/windows/win32/seccrypto/c-c-code-example-using-cryptprotectdata)
8. **Silero Team:** *Silero VAD: Pre-trained Enterprise-Grade Voice Activity Detector*. [https://github.com/snakers4/silero-vad](https://github.com/snakers4/silero-vad)

---

## 23. FINAL SUMMARY

### 23.1 Current Real State
Project Antigravity is a functioning, embodied Windows desktop assistant featuring:
* Sub-second streaming LLM reasoning via Groq LPUs (`openai/gpt-oss-120b`).
* Direct Win32 OS manipulation (workstation locking, window management, process termination, screenshot capture, media control, YouTube downloading).
* Standalone Inno Setup distribution (56.89 MB) isolating an embedded Python 3.10.11 runtime.
* Windows DPAPI-backed secure credential storage with interactive first-run onboarding (`credential_store.py`).
* Completely identity-neutral baseline ready for user profile injection.
* Fully green QA pipeline (45/45 tests passing, zero Ruff lint errors).
* **IMPORTANT:** The `build/Antigravity/app/` staged directory is a **stale pre-refactor copy** containing Gojo identity hardcoded. It must be regenerated from current source files before the next installer build.

### 23.2 Top 5 Immediate Engineering Priorities
1. **~~First-Run API Key Onboarding & DPAPI Storage~~** `[RESOLVED]` Implemented in `credential_store.py`. No crash on first launch.
2. **Tiered Risk & Permission Engine:** Place destructive actions (`taskkill`, `LockWorkStation`, Alt+F4) behind a gated confirmation mechanism to protect against prompt injection.
3. **Staged `build/` Directory Refresh:** Regenerate `build/Antigravity/app/` from current source files before next installer build. Current staged copy is stale with Gojo identity.
4. **SQLite Profile Subsystem:** Implement the relational profile schema to allow users to configure their own assistant name, title, and behavioral lore.
5. **openWakeWord Integration:** Add on-device keyword spotting to enable true hands-free activation.
6. **Model Asset Provenance Audit:** Verify licensing/redistribution rights for `gojo.pth`, `gojo.index`, `gojo.wav`, `rmvpe.pt`, and `hubert_base.pt` before any public distribution. All currently marked NOT VERIFIED.
