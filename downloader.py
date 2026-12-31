"""YouTube/media downloader via yt-dlp.

Features:
  - Size limit (default 2GB) to prevent accidental huge downloads
  - Playlist protection (downloads single video only)
  - Runs download in a background thread to avoid blocking the main loop
  - Supports audio-only mode (MP3 extraction)
"""

import os
import threading
from typing import Any, cast

# pyrefly: ignore [missing-import, untyped-import]
import yt_dlp

from config import DOWNLOADS_DIR
from logger import log

# Maximum file size in bytes (2 GB)
_MAX_FILESIZE = 2 * 1024 * 1024 * 1024

# Domains allowed for downloads — blocks prompt-injection attacks targeting arbitrary URLs
_ALLOWED_DOMAINS = {
    "youtube.com",
    "youtu.be",
    "soundcloud.com",
    "vimeo.com",
    "twitch.tv",
    "dailymotion.com",
    "reddit.com",
    "twitter.com",
    "x.com",
    "instagram.com",
}


def _is_safe_url(url: str) -> bool:
    """Check if URL belongs to an allowed trusted media domain."""
    try:
        from urllib.parse import urlparse

        parsed = urlparse(url)
        if parsed.scheme.lower() not in ("http", "https"):
            return False
        host = (parsed.hostname or "").lower().removeprefix("www.")
        if not host:
            return False
        return any(host == d or host.endswith("." + d) for d in _ALLOWED_DOMAINS)
    except (ValueError, AttributeError):
        return False


def _progress_hook(d):
    """Called by yt-dlp during download to show progress."""
    if d["status"] == "downloading":
        percent = d.get("_percent_str", "?%")
        speed = d.get("_speed_str", "?")
        print(f"\r   📥 {percent} at {speed}", end="", flush=True)
    elif d["status"] == "finished":
        print("\n   ✅ Download finished, processing...")


def _do_download(url, audio_only=False):
    """Internal download function — runs in background thread.

    Returns True on success, False on failure.
    """
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)

    ydl_opts: dict[str, Any] = {
        "outtmpl": os.path.join(DOWNLOADS_DIR, "%(title)s.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,  # Never download entire playlists
        "max_filesize": _MAX_FILESIZE,
        "progress_hooks": [_progress_hook],
    }

    if audio_only:
        ydl_opts.update(
            {
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }
        )
    else:
        ydl_opts.update(
            {
                # Force MP4 container with H.264 codec for maximum compatibility
                "format": "bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/best[ext=mp4][vcodec^=avc1]/best",
                "merge_output_format": "mp4",
            }
        )

    try:
        print(f"📥 Downloading from: {url}")
        with yt_dlp.YoutubeDL(cast(Any, ydl_opts)) as ydl:
            ydl.download([url])
        print("✅ Download Complete! Saved in your Downloads folder.")
        log.info("Download completed: %s", url)
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Download error for %s: %s", url, e)
        print(f"❌ Download Error: {e}")
        return False


# Track active downloads and their results
_active_downloads = set()
_download_results = {}  # url -> bool (True=success, False=failure)
_download_lock = threading.Lock()


def download(url, audio_only=False):
    """Download a video/audio from a URL.

    Validates the URL, prevents duplicate downloads, and runs the download
    in a background thread.

    Args:
        url: The URL to download from
        audio_only: If True, extract audio as MP3

    Returns:
        "FINISHED"   — download completed successfully within ~2s
        "STARTED_BG" — download started and is still running in background
        "DUPLICATE"  — this URL is already being downloaded
        "FAILED"     — URL invalid or download errored out immediately
    """
    # Validate URL
    if not url or not url.startswith(("http://", "https://")):
        print("❌ Invalid URL.")
        return "FAILED"

    # Security: only allow trusted media domains
    if not _is_safe_url(url):
        print("🛡️  Download blocked — domain not in the trusted media allowlist.")
        log.warning("Download blocked for untrusted domain: %s", url)
        return "FAILED"

    # Prevent duplicate downloads of the same URL
    with _download_lock:
        if url in _active_downloads:
            print("⏳ This URL is already being downloaded.")
            return "DUPLICATE"
        _active_downloads.add(url)
        _download_results.pop(url, None)  # Clear any stale result

    def _run():
        success = False
        try:
            success = _do_download(url, audio_only)
        except Exception as e:  # noqa: BLE001
            log.error("Unexpected download thread error: %s", e)
        finally:
            with _download_lock:
                _active_downloads.discard(url)
                _download_results[url] = success  # Store actual result

    # Run in background thread so it doesn't block the assistant
    thread = threading.Thread(target=_run, daemon=True)
    thread.start()

    # Wait briefly to catch immediate failures (bad URL, network down, etc.)
    thread.join(timeout=2.0)

    if not thread.is_alive():
        # Thread finished in <2s — read the actual result
        with _download_lock:
            result = _download_results.pop(url, False)
        return "FINISHED" if result else "FAILED"

    # Still running in background — return honest status
    log.info("Download started in background for: %s", url)
    return "STARTED_BG"
