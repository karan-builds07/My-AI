r"""Antigravity Credential Store -- Windows DPAPI-backed secure API key storage.

Uses the Windows Data Protection API (CryptProtectData / CryptUnprotectData)
to encrypt credentials under the current user's logon key. The encrypted blob
is stored in a small binary file inside the user's AppData\Roaming folder so
it is:
  * User-scoped (another Windows user cannot decrypt it)
  * Stored encrypted -- no plaintext on disk
  * Never logged or exposed in diagnostics

Public API
----------
    save_api_key(key: str) -> None
    load_api_key() -> str | None
    delete_api_key() -> None
    prompt_for_api_key() -> str          # interactive CLI prompt

On non-Windows systems (unit tests, CI), the module falls back to base64
obfuscation so tests can run. This is NOT security -- it exists only to keep
the dev loop functional on non-Windows machines.
"""

import base64
import ctypes
import ctypes.wintypes
import os
import struct
import sys

# ---------------------------------------------------------------------------
# Storage location -- AppData\Roaming\Antigravity\credentials.bin
# ---------------------------------------------------------------------------
_APP_NAME = "Antigravity"
_CRED_FILENAME = "credentials.bin"
_CRED_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), _APP_NAME)
_CRED_PATH = os.path.join(_CRED_DIR, _CRED_FILENAME)

_IS_WINDOWS = sys.platform == "win32"


# ---------------------------------------------------------------------------
# DPAPI wrappers (Windows only)
# ---------------------------------------------------------------------------
if _IS_WINDOWS:

    class _DATA_BLOB(ctypes.Structure):
        _fields_ = [
            ("cbData", ctypes.wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_char)),
        ]

    _crypt32 = ctypes.windll.crypt32
    _kernel32 = ctypes.windll.kernel32

    def _dpapi_protect(plaintext: bytes) -> bytes:
        """Encrypt bytes with DPAPI (user-scoped)."""
        buf = ctypes.create_string_buffer(plaintext, len(plaintext))
        blob_in = _DATA_BLOB(
            len(plaintext),
            ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)),
        )
        blob_out = _DATA_BLOB()
        ok = _crypt32.CryptProtectData(
            ctypes.byref(blob_in),
            None,  # description
            None,  # optional entropy
            None,  # reserved
            None,  # prompt struct
            0,  # flags
            ctypes.byref(blob_out),
        )
        if not ok:
            raise RuntimeError(f"CryptProtectData failed: {_kernel32.GetLastError()}")
        encrypted = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        _kernel32.LocalFree(blob_out.pbData)
        return encrypted

    def _dpapi_unprotect(ciphertext: bytes) -> bytes:
        """Decrypt bytes with DPAPI (user-scoped)."""
        buf = ctypes.create_string_buffer(ciphertext, len(ciphertext))
        blob_in = _DATA_BLOB(
            len(ciphertext),
            ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)),
        )
        blob_out = _DATA_BLOB()
        ok = _crypt32.CryptUnprotectData(
            ctypes.byref(blob_in),
            None,  # description
            None,  # optional entropy
            None,  # reserved
            None,  # prompt struct
            0,  # flags
            ctypes.byref(blob_out),
        )
        if not ok:
            raise RuntimeError(f"CryptUnprotectData failed: {_kernel32.GetLastError()}")
        plaintext = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        _kernel32.LocalFree(blob_out.pbData)
        return plaintext

else:
    # Non-Windows fallback -- base64 obfuscation only. Not real security.
    def _dpapi_protect(plaintext: bytes) -> bytes:
        return base64.b64encode(plaintext)

    def _dpapi_unprotect(ciphertext: bytes) -> bytes:
        return base64.b64decode(ciphertext)


# ---------------------------------------------------------------------------
# Magic header -- detect corrupt / incompatible blobs
# ---------------------------------------------------------------------------
_MAGIC = b"AGY1"  # Antigravity credential blob v1


def save_api_key(key: str) -> None:
    """Encrypt and persist the Groq API key using DPAPI.

    Args:
        key: The plaintext API key string.

    Raises:
        RuntimeError: If DPAPI encryption fails.
        OSError: If the credential file cannot be written.
    """
    os.makedirs(_CRED_DIR, exist_ok=True)
    payload = key.encode("utf-8")
    encrypted = _dpapi_protect(payload)
    tmp_path = f"{_CRED_PATH}.tmp"
    with open(tmp_path, "wb") as fh:
        fh.write(_MAGIC)
        fh.write(struct.pack("<I", len(encrypted)))
        fh.write(encrypted)
    os.replace(tmp_path, _CRED_PATH)


def load_api_key() -> "str | None":
    """Load and decrypt the Groq API key from DPAPI storage.

    Returns:
        The plaintext API key string, or None if not stored / unreadable.
    """
    if not os.path.exists(_CRED_PATH):
        return None
    try:
        with open(_CRED_PATH, "rb") as fh:
            magic = fh.read(4)
            if magic != _MAGIC:
                return None  # Incompatible or corrupt blob
            length_bytes = fh.read(4)
            if len(length_bytes) != 4:
                return None
            length = struct.unpack("<I", length_bytes)[0]
            encrypted = fh.read(length)
            if len(encrypted) != length:
                return None
        plaintext = _dpapi_unprotect(encrypted)
        return plaintext.decode("utf-8").strip()
    except Exception:  # noqa: BLE001
        return None  # Corrupt blob -- treat as not stored


def delete_api_key() -> None:
    """Remove the stored credential file."""
    try:
        if os.path.exists(_CRED_PATH):
            os.remove(_CRED_PATH)
    except OSError:
        pass


def prompt_for_api_key() -> str:
    """Interactive CLI prompt that collects the Groq API key from the user.

    Called exactly once on first launch when no stored credential is found.
    Validates basic key format before returning. Does NOT save the key --
    the caller must call save_api_key() after receiving the return value.
    """
    print()
    print("=" * 62)
    print("  MY AI -- FIRST-RUN SETUP")
    print("=" * 62)
    print()
    print("  A Groq API key is required to power the AI assistant.")
    print()
    print("  How to get your free API key:")
    print("    1. Visit  https://console.groq.com/keys")
    print("    2. Sign in or create a free account.")
    print("    3. Click 'Create API Key' and copy the key.")
    print()
    print("  Your key will be encrypted and stored securely using")
    print("  the Windows Data Protection API (DPAPI). It is never")
    print("  written to any plain-text file and is only accessible")
    print("  to your Windows user account.")
    print()

    while True:
        try:
            key = input("  Paste your Groq API key here: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Setup cancelled. Exiting.")
            sys.exit(0)

        if not key:
            print("  Warning: Key cannot be empty. Please try again.")
            continue
        if not key.startswith("gsk_"):
            print(
                "  Warning: Groq API keys start with 'gsk_'. This doesn't look right."
            )
            print("    Double-check the key and try again (or press Ctrl+C to cancel).")
            continue
        if len(key) < 50:
            print("  Warning: Key looks too short (expected 50+ characters).")
            print("    Double-check the key and try again.")
            continue

        print()
        print("  Key accepted. Encrypting with Windows DPAPI...")
        return key
