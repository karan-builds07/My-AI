"""Tests for the DPAPI credential store module."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class TestCredentialStore(unittest.TestCase):
    """Test save/load/delete round-trip for credential_store."""

    def setUp(self):
        """Point the store at a temp path so we don't pollute real AppData."""
        import credential_store as cs

        self._orig_cred_path = cs._CRED_PATH
        self._orig_cred_dir = cs._CRED_DIR
        import tempfile

        self._tmp_dir = tempfile.mkdtemp()
        cs._CRED_DIR = self._tmp_dir
        cs._CRED_PATH = os.path.join(self._tmp_dir, "test_credentials.bin")

    def tearDown(self):
        import credential_store as cs

        cs._CRED_PATH = self._orig_cred_path
        cs._CRED_DIR = self._orig_cred_dir
        import shutil

        shutil.rmtree(self._tmp_dir, ignore_errors=True)

    def test_save_and_load_roundtrip(self):
        """Key saved must be returned unchanged by load."""
        import credential_store as cs

        test_key = "gsk_" + "A" * 52
        cs.save_api_key(test_key)
        result = cs.load_api_key()
        self.assertEqual(result, test_key)

    def test_load_returns_none_when_missing(self):
        """load_api_key() returns None when no credential file exists."""
        import credential_store as cs

        result = cs.load_api_key()
        self.assertIsNone(result)

    def test_delete_removes_file(self):
        """delete_api_key() removes the credential file."""
        import credential_store as cs

        cs.save_api_key("gsk_" + "B" * 52)
        self.assertTrue(os.path.exists(cs._CRED_PATH))
        cs.delete_api_key()
        self.assertFalse(os.path.exists(cs._CRED_PATH))

    def test_load_corrupt_blob_returns_none(self):
        """load_api_key() returns None gracefully for a corrupt blob."""
        import credential_store as cs

        with open(cs._CRED_PATH, "wb") as fh:
            fh.write(b"XXXX\x00\x00\x00\x00garbage data")
        result = cs.load_api_key()
        self.assertIsNone(result)

    def test_load_returns_none_after_delete(self):
        """load_api_key() returns None after delete_api_key()."""
        import credential_store as cs

        cs.save_api_key("gsk_" + "C" * 52)
        cs.delete_api_key()
        result = cs.load_api_key()
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
