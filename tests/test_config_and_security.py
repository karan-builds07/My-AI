"""Tests for config loading, downloader URL safety, settings persistence, and None-client guards."""

import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import brain
import config
import downloader
import ears
import settings


class TestConfigAndCompatibility(unittest.TestCase):
    def test_version_and_user_agent_aligned(self):
        self.assertEqual(config.APP_VERSION, "1.2.0")
        self.assertEqual(
            config.USER_AGENT_STRING, f"MyAIAssistant/{config.APP_VERSION}"
        )

    def test_cuda_compatibility_exports(self):
        self.assertIsInstance(config.CUDA_DEVICE, str)
        self.assertTrue(len(config.CUDA_DEVICE) > 0)
        self.assertIsInstance(config.is_cuda_available(), bool)

    def test_reinitialize_rejects_empty_key(self):
        with self.assertRaises(ValueError):
            config.reinitialize_groq_client("   ")

    def test_cfg_precedence_env_over_settings(self):
        with (
            patch.dict(os.environ, {"PRIMARY_MODEL": "env-model"}, clear=False),
            patch("settings.get", return_value="settings-model"),
        ):
            self.assertEqual(
                config._cfg("PRIMARY_MODEL", "primary_model", "default-model"),
                "env-model",
            )

    def test_cfg_falls_back_to_settings_then_default(self):
        with (
            patch.dict(os.environ, {}, clear=False),
            patch("settings.get", return_value="settings-model"),
        ):
            os.environ.pop("TEST_MISSING_ENV_KEY", None)
            self.assertEqual(
                config._cfg("TEST_MISSING_ENV_KEY", "primary_model", "default-model"),
                "settings-model",
            )
        with (
            patch.dict(os.environ, {}, clear=False),
            patch("settings.get", return_value=""),
        ):
            os.environ.pop("TEST_MISSING_ENV_KEY", None)
            self.assertEqual(
                config._cfg("TEST_MISSING_ENV_KEY", "primary_model", "default-model"),
                "default-model",
            )


class TestDownloaderAllowlist(unittest.TestCase):
    def test_allowed_domains_and_subdomains(self):
        self.assertTrue(downloader._is_safe_url("https://youtube.com/watch?v=abc"))
        self.assertTrue(downloader._is_safe_url("https://www.youtube.com/watch?v=abc"))
        self.assertTrue(downloader._is_safe_url("https://m.youtube.com/watch?v=abc"))
        self.assertTrue(downloader._is_safe_url("https://youtu.be/abc"))
        self.assertTrue(downloader._is_safe_url("https://soundcloud.com/artist/track"))

    def test_blocks_untrusted_spoofed_and_non_http_urls(self):
        self.assertFalse(downloader._is_safe_url("https://evil.com/payload.exe"))
        self.assertFalse(downloader._is_safe_url("https://notyoutube.com/watch?v=abc"))
        self.assertFalse(downloader._is_safe_url("https://youtube.com@evil.com/x"))
        self.assertFalse(downloader._is_safe_url("file:///C:/Windows/System32/cmd.exe"))
        self.assertFalse(downloader._is_safe_url("javascript:alert(1)"))
        self.assertFalse(downloader._is_safe_url(""))


class TestSettingsStore(unittest.TestCase):
    def setUp(self):
        self._orig_dir = settings._SETTINGS_DIR
        self._orig_path = settings._SETTINGS_PATH
        self._orig_cache = settings._cache
        self._tmp_dir = tempfile.mkdtemp()
        settings._SETTINGS_DIR = self._tmp_dir
        settings._SETTINGS_PATH = os.path.join(self._tmp_dir, "settings.json")
        settings._cache = None

    def tearDown(self):
        settings._SETTINGS_DIR = self._orig_dir
        settings._SETTINGS_PATH = self._orig_path
        settings._cache = self._orig_cache
        shutil.rmtree(self._tmp_dir, ignore_errors=True)

    def test_defaults_match_config(self):
        data = settings.load_settings()
        self.assertEqual(data["version"], config.APP_VERSION)
        self.assertEqual(data["primary_model"], "llama-3.3-70b-versatile")
        self.assertEqual(data["user_name"], "User")

    def test_set_get_and_reset(self):
        settings.set("theme", "light")
        self.assertEqual(settings.get("theme"), "light")
        settings._cache = None
        self.assertEqual(settings.get("theme"), "light")
        settings.reset_to_defaults()
        self.assertEqual(settings.get("theme"), "dark")

    def test_corrupt_settings_falls_back_to_defaults(self):
        with open(settings._SETTINGS_PATH, "w", encoding="utf-8") as fh:
            fh.write("{corrupt json")
        data = settings.load_settings()
        self.assertEqual(data["version"], config.APP_VERSION)


class TestMissingGroqClientGuards(unittest.TestCase):
    def test_brain_think_stream_handles_none_client(self):
        with patch.object(config, "groq_client", None):
            chunks = list(brain.think_stream("hello"))
        self.assertEqual(len(chunks), 1)
        self.assertIn("API key not configured", chunks[0])

    def test_ears_listen_handles_none_client(self):
        class FakeAudio:
            def get_wav_data(self):
                return b"RIFF"

        with (
            patch.object(config, "groq_client", None),
            patch.object(ears.recognizer, "listen", return_value=FakeAudio()),
        ):
            self.assertIsNone(ears.listen(None))


if __name__ == "__main__":
    unittest.main()
