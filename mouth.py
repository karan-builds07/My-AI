"""Antigravity Voice Engine — Single source of truth for all TTS output.

Provides:
  - speak(text): Full pipeline: Edge TTS → RVC voice clone → playback (with safe CPU/base fallback)
  - speak_fast(text): Lightweight: Edge TTS → direct playback (no RVC)
  - speak_stream(sentence_iter): Pipelined streaming TTS (concurrent synthesis & playback, <500ms latency)

Both modes auto-detect Hindi (Devanagari) vs English and pick the right voice.
"""

import asyncio
import atexit
import os
import queue
import re
import tempfile
import threading

import edge_tts  # type: ignore
import pygame  # type: ignore

from config import (
    ASSISTANT_NAME,
    CUDA_DEVICE,
    RVC_INDEX_PATH,
    RVC_MODEL_PATH,
    VOICE_EN,
    VOICE_HI,
    is_cuda_available,
)
from logger import log

# ---------------------------------------------------------
# AUDIO SUBSYSTEM — initialized once, cleaned up on exit
# ---------------------------------------------------------
pygame.mixer.init()
_clock = pygame.time.Clock()


def _cleanup():
    """Graceful shutdown of audio subsystem."""
    try:
        pygame.mixer.music.stop()
        pygame.mixer.quit()
        log.info("Audio subsystem shut down cleanly")
    except Exception as e:  # noqa: BLE001
        log.debug("Audio cleanup error: %s", e)


atexit.register(_cleanup)


# ---------------------------------------------------------
# SLANG PRONUNCIATION FIXER (shared by all TTS paths)
# ---------------------------------------------------------
_SLANG_MAP = {
    r"\blol\b": "lawl",
    r"\bwtf\b": "what the fuck",
    r"\bwth\b": "what the hell",
    r"\bomg\b": "oh my god",
    r"\brnc\b": "right now bro",
    r"\bbtw\b": "by the way",
    r"\bidk\b": "I don't know",
    r"\bbrb\b": "be right back",
    r"\bsmh\b": "shaking my head",
    r"\bimo\b": "in my opinion",
}


def fix_slang_pronunciation(text):
    """Replace internet slang with pronounceable equivalents for TTS."""
    for pattern, replacement in _SLANG_MAP.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text


# ---------------------------------------------------------
# VOICE SELECTION
# ---------------------------------------------------------
def _pick_voice(text):
    """Auto-detect language and return the appropriate Edge TTS voice."""
    if re.search(r"[\u0900-\u097F]", text):
        return VOICE_HI  # Native Hindi male voice
    return VOICE_EN  # Indian-English male voice


# ---------------------------------------------------------
# LAZY-LOADED RVC VOICE FILTER
# Only loads models into GPU VRAM on first speak() call,
# not at import time. Saves 5-15s if mouth.py is imported but unused.
# ---------------------------------------------------------
_vc = None  # Loaded on first speak() call


def _get_vc():
    """Lazy-load the RVC voice cloner into GPU VRAM on first use with safe fallback."""
    global _vc
    if _vc is None:
        if not RVC_MODEL_PATH:
            log.info("RVC_MODEL_NAME is not configured; RVC voice filter disabled.")
            return None

        if not is_cuda_available():
            log.warning(
                "CUDA is not available on this system; skipping RVC GPU voice filter."
            )
            return None

        model_path = RVC_MODEL_PATH
        index_path = RVC_INDEX_PATH

        if not os.path.exists(model_path):
            log.warning(
                "RVC model weight '%s' not found; skipping RVC filter.", model_path
            )
            return None

        try:
            from rvc_python.infer import RVCInference as VoiceClone  # type: ignore

            print("\n🧠 Loading RVC Voice Filter into GPU VRAM...")
            _vc = VoiceClone(
                model_path=model_path,
                index_path=index_path if os.path.exists(index_path) else "",
                device=CUDA_DEVICE,
            )
            print("✅ Local RVC Engine Loaded!")
            log.info("RVC voice filter loaded into GPU VRAM")
        except Exception as e:  # noqa: BLE001
            log.error(
                "Failed to load RVC engine: %s (falling back to base Edge-TTS)", e
            )
            _vc = None
    return _vc


# ---------------------------------------------------------
# CORE TTS GENERATION
# ---------------------------------------------------------
async def _generate_base_audio(text, output_path, voice=None, rate="+25%"):
    """Generate base TTS audio using Edge TTS."""
    if voice is None:
        voice = _pick_voice(text)
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    await communicate.save(output_path)


def _play_audio(filepath):
    """Play an audio file through pygame and block until finished."""
    pygame.mixer.music.load(filepath)
    pygame.mixer.music.play()
    try:
        while pygame.mixer.music.get_busy():
            _clock.tick(10)
    finally:
        try:
            pygame.mixer.music.unload()
        except Exception:  # noqa: BLE001, S110
            pass


def _run_async(coro):
    """Safely run a coroutine regardless of whether an event loop is already running.

    asyncio.run() raises RuntimeError if called from a thread that already has
    a running event loop. This wrapper handles both cases cleanly.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop is None or not loop.is_running():
        # Normal case: no running loop
        return asyncio.run(coro)
    else:
        # Called from inside an async context — run in a thread pool
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(asyncio.run, coro)
            return future.result()


# ---------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------
def speak(text):
    """Full TTS pipeline: Edge TTS → RVC voice clone → playback.

    Used when high-quality neural voice cloning is enabled (e.g., main voice mode with GPU).
    Uses tempfile for all intermediate audio to avoid collisions and stale-file
    locking issues on Windows.
    """
    _pfx = f"{ASSISTANT_NAME.lower()}_" if ASSISTANT_NAME else "assistant_"
    with tempfile.NamedTemporaryFile(
        suffix=".mp3", prefix=f"{_pfx}base_", delete=False
    ) as base_tmp:
        base_audio = base_tmp.name
    with tempfile.NamedTemporaryFile(
        suffix=".wav", prefix=f"{_pfx}final_", delete=False
    ) as final_tmp:
        final_audio = final_tmp.name

    try:
        # 1. Fix slang for better pronunciation
        text = fix_slang_pronunciation(text)

        # 2. Generate base audio using Edge TTS
        _run_async(_generate_base_audio(text, base_audio))

        # 3. Apply RVC voice filter (lazy-loaded on first call with fallback)
        vc = _get_vc()
        if vc is not None:
            try:
                vc.set_params(f0up_key=-4, f0method="rmvpe", index_rate=0.75)
                vc.infer_file(base_audio, final_audio)
                _play_audio(final_audio)
            except Exception as rvc_err:  # noqa: BLE001
                log.warning(
                    "RVC inference failed: %s (falling back to base Edge-TTS)", rvc_err
                )
                print(
                    f"⚠️ RVC voice filter failed: {rvc_err}. Playing base audio instead."
                )
                _play_audio(base_audio)
        else:
            # Fallback: Play base Edge-TTS audio directly
            _play_audio(base_audio)

    except Exception as e:  # noqa: BLE001
        log.error("Voice generation error: %s", e)
        print(f"❌ Voice Generation Error: {e}")
    finally:
        for f in (base_audio, final_audio):
            try:
                os.remove(f)
            except OSError:
                pass


def speak_fast(text, voice=None, rate="+15%"):
    """Lightweight TTS: Edge TTS → direct playback (no RVC).

    Used for live_call mode where low latency matters more than voice quality.

    Args:
        text:  Text to speak.
        voice: Edge TTS voice name. If None (default), auto-detects Hindi vs English
               via _pick_voice() so that Hindi Devanagari responses are voiced correctly.
        rate:  Speech rate modifier (default +15% for natural pace).
    """
    _pfx = f"{ASSISTANT_NAME.lower()}_" if ASSISTANT_NAME else "assistant_"
    with tempfile.NamedTemporaryFile(
        suffix=".mp3", prefix=f"{_pfx}fast_", delete=False
    ) as tmp:
        tmp_file = tmp.name

    try:
        text = fix_slang_pronunciation(text)
        _run_async(_generate_base_audio(text, tmp_file, voice=voice, rate=rate))
        _play_audio(tmp_file)
    except Exception as e:  # noqa: BLE001
        log.error("Fast TTS error: %s", e)
        print(f"❌ TTS Error: {e}")
    finally:
        try:
            os.remove(tmp_file)
        except OSError:
            pass


def speak_stream(sentence_iterator, voice=None, rate="+15%"):
    """Pipelined streaming TTS: synthesizes upcoming sentences concurrently while playing current one.

    Drastically cuts time-to-first-sound down to <500ms for live call mode.

    Args:
        sentence_iterator: Generator or iterable yielding complete sentences.
        voice: Edge TTS voice name (auto-detected if None).
        rate: Speech rate modifier.
    """
    audio_queue: queue.Queue[str | None] = queue.Queue(maxsize=3)
    error_event = threading.Event()

    def _producer():
        try:
            for sentence in sentence_iterator:
                if error_event.is_set():
                    break
                sentence_clean = fix_slang_pronunciation(sentence).strip()
                if not sentence_clean:
                    continue

                _pfx = f"{ASSISTANT_NAME.lower()}_" if ASSISTANT_NAME else "assistant_"
                with tempfile.NamedTemporaryFile(
                    suffix=".mp3", prefix=f"{_pfx}stream_", delete=False
                ) as tmp:
                    tmp_file = tmp.name

                try:
                    _run_async(
                        _generate_base_audio(
                            sentence_clean, tmp_file, voice=voice, rate=rate
                        )
                    )
                    audio_queue.put(tmp_file)
                except Exception as gen_err:  # noqa: BLE001
                    log.error("Error generating stream chunk: %s", gen_err)
                    try:
                        os.remove(tmp_file)
                    except OSError:
                        pass
        except Exception as err:  # noqa: BLE001
            log.error("Stream producer error: %s", err)
        finally:
            audio_queue.put(None)

    producer_thread = threading.Thread(target=_producer, daemon=True)
    producer_thread.start()

    try:
        while True:
            audio_file = audio_queue.get()
            if audio_file is None:
                break
            try:
                _play_audio(audio_file)
            finally:
                try:
                    os.remove(audio_file)
                except OSError:
                    pass
    except KeyboardInterrupt:
        error_event.set()
        log.info("Streaming playback interrupted by user")
        try:
            pygame.mixer.music.stop()
        except Exception:  # noqa: BLE001, S110
            pass
        raise
    finally:
        # Drain any leftover files in queue so they don't leak on disk
        while not audio_queue.empty():
            try:
                leftover = audio_queue.get_nowait()
                if leftover and os.path.exists(leftover):
                    os.remove(leftover)
            except Exception:  # noqa: BLE001, S110
                pass
