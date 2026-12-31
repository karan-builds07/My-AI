"""Antigravity Live Call Mode — Voice-in, Voice-out.

Listens via microphone, transcribes with Groq Whisper, thinks via brain,
speaks response via mouth.speak_stream().
"""

import atexit
import io
import sys
import time

import speech_recognition as sr

import brain
import commands
import ears
import mouth
from config import APP_VERSION, ASSISTANT_LABEL, ASSISTANT_NAME
from logger import log

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass


# ---------------------------------------------------------
# GRACEFUL SHUTDOWN
# ---------------------------------------------------------
def _shutdown():
    """Clean up resources on exit."""
    log.info("Live call mode shutting down")
    # mouth.py handles its own pygame cleanup via atexit


def _drain_mic(recognizer, settle_seconds=0.6):
    """Drain microphone buffer and let room audio settle after TTS playback.

    Without this, the microphone immediately picks up room reverberations of
    the assistant's own voice on the next listen() cycle, causing an acoustic self-echo
    loop where the assistant transcribes and responds to itself.

    Strategy:
      - Temporarily raise energy_threshold so stray audio is not triggered
      - Sleep briefly to let speaker output decay in the room
      - Restore the original threshold so normal speech is detected correctly
    """
    original_threshold = recognizer.energy_threshold
    # Temporarily silence the recognizer so it won't trigger on reverb
    recognizer.energy_threshold = max(original_threshold * 3, 4000)
    time.sleep(settle_seconds)
    recognizer.energy_threshold = original_threshold


# ---------------------------------------------------------
# MAIN LOOP
# ---------------------------------------------------------
if __name__ == "__main__":
    atexit.register(_shutdown)  # Only register when actually running, not when imported

    print("=====================================================")
    print(f"🚀 MY AI v{APP_VERSION} — VOICE MODE")
    print("Say 'quit', 'goodbye', or press Ctrl+C to stop.")
    print("=====================================================")

    try:
        # Microphone stays open for the entire session
        with sr.Microphone() as source:
            # Calibrate ONCE at startup via ears module
            ears.calibrate(source, duration=2.0)

            while True:
                print("\n🟢 Listening... (Speak naturally whenever you're ready)")

                try:
                    text = ears.listen(source, timeout=None, phrase_time_limit=15)

                    if text is None:
                        continue

                    # Voice kill-switches — natural phrases
                    lower_input = text.lower()
                    exit_phrases = [
                        "shut down",
                        "exit",
                        "quit",
                        "goodbye",
                        "bye",
                        "stop listening",
                    ]
                    if ASSISTANT_NAME:
                        exit_phrases.append(f"{ASSISTANT_NAME.lower()} quit")
                    if any(phrase in lower_input for phrase in exit_phrases):
                        print("Hanging up...")
                        break

                    # Route through the central command processor
                    text = commands.process(text)

                    # Thinks and streams response sentence-by-sentence directly into TTS
                    # Retry up to 3 times on network failures
                    print(f"🔵 {ASSISTANT_LABEL}: ", end="", flush=True)
                    _responded = False
                    for _attempt in range(3):
                        try:
                            mouth.speak_stream(brain.think_stream(text))
                            _responded = True
                            break
                        except Exception as _net_err:  # noqa: BLE001
                            if _attempt < 2:
                                log.warning(
                                    "Response attempt %d failed: %s",
                                    _attempt + 1,
                                    _net_err,
                                )
                                print(
                                    f"\n⚠️  Connection hiccup, retrying ({_attempt + 1}/3)..."
                                )
                                time.sleep(1.5)
                            else:
                                log.error(
                                    "All 3 response attempts failed: %s", _net_err
                                )
                                print(
                                    "\n❌ Could not reach AI server. Check your internet and speak again."
                                )

                    # Drain mic buffer — prevents assistant from hearing its own voice
                    # and triggering on room reverberations from the speaker.
                    if _responded:
                        _drain_mic(ears.recognizer)

                except KeyboardInterrupt:
                    print("\nHanging up...")
                    break
                except Exception as e:  # noqa: BLE001
                    # Catch-all: log the error and keep the loop alive
                    log.error("Live call loop error: %s", e, exc_info=True)
                    print(f"\n❌ Hiccup: {e}")
                    print("   (Recovering... say something again)")
                    continue

    except KeyboardInterrupt:
        print("\nHanging up...")
    except Exception as e:  # noqa: BLE001
        log.critical("Fatal error in live call mode: %s", e, exc_info=True)
        print(f"\n💀 Fatal error: {e}")
    finally:
        print("👋 Live call ended.")
