"""Centralized logging for Antigravity Assistant.

Usage:
    from logger import log
    log.info("Something happened")
    log.debug("Detailed debug info")
    log.error("Something broke: %s", err)
    log.warning("Heads up: %s", warning)

User-facing output (like "🔵 Assistant:") should still use print().
This module handles debug, diagnostic, and error logging.
"""

import io
import logging
import os
import sys

try:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, io.UnsupportedOperation):
    pass

_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_logs_dir = os.path.join(os.path.dirname(_this_dir), "logs")
if os.path.exists(_parent_logs_dir):
    _LOG_DIR = _parent_logs_dir
    _LOG_FILE = os.path.join(_LOG_DIR, "antigravity.log")
else:
    _LOG_DIR = _this_dir
    _LOG_FILE = os.path.join(_LOG_DIR, "antigravity.log")


def _setup_logger():
    """Configure and return the application logger."""
    logger = logging.getLogger("antigravity")
    logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers if module is re-imported
    if logger.handlers:
        return logger

    # File handler — captures everything (DEBUG+)
    try:
        file_handler = logging.FileHandler(_LOG_FILE, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(module)s:%(lineno)d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        file_handler.setFormatter(file_fmt)
        logger.addHandler(file_handler)
    except OSError:
        # If we can't write to the log file, continue without file logging
        pass

    # Console handler — only warnings and errors (user shouldn't see debug spam)
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.WARNING)
    console_fmt = logging.Formatter("%(levelname)s: %(message)s")
    console_handler.setFormatter(console_fmt)
    logger.addHandler(console_handler)

    return logger


log = _setup_logger()
