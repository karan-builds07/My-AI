"""Antigravity Assistant — Text Mode Entry Point.

Text-in, text-out mode. Type messages, get responses.
For voice mode, run live_call.py instead.
"""

import atexit
import io
import sys

import brain
import commands
from config import ASSISTANT_LABEL, ASSISTANT_NAME
from logger import log

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass


def _shutdown():
    """Graceful shutdown — clean up resources."""
    log.info("Text mode shutting down")
    if ASSISTANT_NAME:
        print(f"\n👋 {ASSISTANT_NAME} out.")
    else:
        print("\n👋 My AI shutting down.")


def main():
    atexit.register(_shutdown)

    print("🟢 Phase 2 (Text Mode) Online. [TEXT IN -> TEXT OUT ONLY]")
    print("Type 'exit' to shut down. Type 'forget' to clear memory.")

    while True:
        try:
            # 1. You type your message in the terminal
            user_input = input("\n⌨️ You (type here): ")

            # Secret kill-switch to safely close the program
            if user_input.lower() in ["exit", "quit"]:
                print("Shutting down...")
                break

            # Memory wipe command
            if user_input.lower() in ["forget", "/forget", "clear memory"]:
                brain.clear_history()
                continue

            # Skip empty input
            if not user_input.strip():
                continue

            # 2. Route through the central command processor
            #    Handles: screenshots, lock screen, volume, media, apps, clipboard, downloads
            user_input = commands.process(user_input)

            # 3. Stream response to terminal
            print(f"🔵 {ASSISTANT_LABEL}: ", end="", flush=True)
            brain.think(user_input)

        except KeyboardInterrupt:
            print("\nShutting down...")
            break
        except EOFError:
            # Input stream closed (piped input finished)
            break
        except Exception as e:  # noqa: BLE001
            log.error("Main loop error: %s", e, exc_info=True)
            print(f"\n❌ System hiccup: {e}")
            continue


if __name__ == "__main__":
    main()
