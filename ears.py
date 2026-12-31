"""Ears module — microphone input and Groq Whisper transcription.

Provides:
  - calibrate(source): One-time ambient noise calibration
  - listen(source): Listen and transcribe speech
"""

import io
import sys
import time

import speech_recognition as sr

import config
from config import ASSISTANT_NAME, WHISPER_MODEL
from logger import log

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass

recognizer = sr.Recognizer()

# Minimum energy threshold floor — prevents the recognizer from
# being set too low by calibration in very quiet environments
_MIN_ENERGY_THRESHOLD = 300


def calibrate(source, duration=2.0):
    """Calibrate microphone for background noise. Call ONCE at startup.

    Uses the calibrated value from adjust_for_ambient_noise() with:
    - A minimum floor to prevent false triggers in dead-silent rooms
    - Dynamic energy threshold enabled so it adapts over time
    """
    print("\n⚙️ Calibrating background noise... (Please stay quiet)")
    recognizer.adjust_for_ambient_noise(source, duration=duration)

    # Enforce a minimum floor, but trust calibration if it's higher
    if recognizer.energy_threshold < _MIN_ENERGY_THRESHOLD:
        recognizer.energy_threshold = _MIN_ENERGY_THRESHOLD
        log.info(
            "Energy threshold floored to %d (calibrated value was too low)",
            _MIN_ENERGY_THRESHOLD,
        )
    else:
        log.info("Energy threshold calibrated to %.0f", recognizer.energy_threshold)

    # Enable dynamic adjustment so the threshold adapts over time
    recognizer.dynamic_energy_threshold = True
    recognizer.pause_threshold = 2.0
    print(f"✅ Calibration complete! (threshold: {recognizer.energy_threshold:.0f})")


def listen(source, timeout=None, phrase_time_limit=15):
    """Listen for speech from an already-open microphone source.

    Args:
        source: An open sr.Microphone() context
        timeout: Max seconds to wait for speech to start (None = wait forever)
        phrase_time_limit: Max seconds a single phrase can last

    Returns:
        Transcribed text string, or None if nothing was heard.
    """
    try:
        audio = recognizer.listen(
            source, timeout=timeout, phrase_time_limit=phrase_time_limit
        )

        print("⚡ Transcribing...")
        start_time = time.time()

        if config.groq_client is None:
            log.warning("Groq client not initialized; cannot transcribe audio")
            return None

        wav_bytes = audio.get_wav_data()
        transcription = config.groq_client.audio.transcriptions.create(
            file=("input.wav", wav_bytes),
            model=WHISPER_MODEL,
            prompt=f"{ASSISTANT_NAME}, clipboard, btw, code, download",
            response_format="text",
            # No 'language' param — let Whisper auto-detect Hindi/Punjabi/English
        )

        gen_time = round(time.time() - start_time, 2)

        raw_text = getattr(transcription, "text", str(transcription))
        text = str(raw_text).strip()
        if text:
            print(f"🗣️ You said: {text}  ({gen_time}s)")
            return text
        return None

    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except Exception as e:  # noqa: BLE001
        log.error("Listening error: %s", e)
        return None
