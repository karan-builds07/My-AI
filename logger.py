"""Centralized logging for Antigravity / My AI.

Writes rotating log files to %LOCALAPPDATA%\\MyAI\\logs (max 5 MB, 3 backups)
so disk usage is bounded and old logs are automatically pruned.

Usage:
    from logger import log
    log.info("Something happened")
    log.debug("Detailed debug info")
    log.error("Something broke: %s", err)
    log.warning("Heads up: %s", warning)

User-facing output (like "🔵 Assistant:") should still use print().
This module handles debug, diagnostic, and error logging only.
"""

import io
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass

# ---------------------------------------------------------------------------
# Log directory — %LOCALAPPDATA%\MyAI\logs (production)
# Falls back to project root if LocalAppData is unavailable.
# ---------------------------------------------------------------------------
_LOCAL_APP_DATA = os.environ.get("LOCALAPPDATA", "")
if _LOCAL_APP_DATA:
    _LOG_DIR = os.path.join(_LOCAL_APP_DATA, "MyAI", "logs")
else:
    _LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")

_LOG_FILE = os.path.join(_LOG_DIR, "myai.log")

# ---------------------------------------------------------------------------
# Max 5 MB per file, keep 3 backups → max ~20 MB total log storage
# ---------------------------------------------------------------------------
_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
_BACKUP_COUNT = 3


def _setup_logger() -> logging.Logger:
    """Configure and return the production application logger."""
    logger = logging.getLogger("myai")
    logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers if module is re-imported
    if logger.handlers:
        return logger

    # Ensure the log directory exists before attaching handlers
    try:
        os.makedirs(_LOG_DIR, exist_ok=True)
    except OSError:
        pass

    # -----------------------------------------------------------------------
    # Rotating file handler — captures DEBUG and above
    # -----------------------------------------------------------------------
    try:
        file_handler = RotatingFileHandler(
            _LOG_FILE,
            maxBytes=_MAX_BYTES,
            backupCount=_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(module)s:%(lineno)d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(file_fmt)
        logger.addHandler(file_handler)
    except OSError:
        # If we cannot write to the log file (e.g. sandboxed environment),
        # continue without file logging — the console handler below still works.
        pass

    # -----------------------------------------------------------------------
    # Console handler — only WARNING and above (users should not see debug spam)
    # -----------------------------------------------------------------------
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.WARNING)
    console_fmt = logging.Formatter("%(levelname)s: %(message)s")
    console_handler.setFormatter(console_fmt)
    logger.addHandler(console_handler)

    return logger


log = _setup_logger()
