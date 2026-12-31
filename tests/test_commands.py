import os
import sys
import unittest
from unittest.mock import patch

# Ensure project root is in sys.path for direct execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import commands


class TestCommands(unittest.TestCase):
    @patch("system_utils.lock_screen")
    def test_lock_screen_imperative(self, mock_lock):
        mock_lock.return_value = True
        result = commands.process("lock the screen")
        mock_lock.assert_called_once_with(delay=0)
        self.assertIn("Tell the user that you just locked their screen", result)

    @patch("system_utils.lock_screen")
    def test_lock_screen_delay(self, mock_lock):
        mock_lock.return_value = True
        result = commands.process("lock my screen in 15 seconds")
        mock_lock.assert_called_once_with(delay=15)
        self.assertIn("15 seconds", result)

    @patch("system_utils.lock_screen")
    def test_lock_screen_question_not_triggered(self, mock_lock):
        result = commands.process("Why didn't you lock the screen?")
        mock_lock.assert_not_called()
        self.assertEqual(result, "Why didn't you lock the screen?")

        result2 = commands.process("How can I lock my laptop?")
        mock_lock.assert_not_called()
        self.assertEqual(result2, "How can I lock my laptop?")

    @patch("media_controls.volume_up")
    def test_volume_up_trigger(self, mock_vol):
        mock_vol.return_value = True
        result = commands.process("volume up please")
        mock_vol.assert_called_once()
        self.assertIn("cranked the volume up", result)

    @patch("media_controls.mute_toggle")
    def test_mute_trigger(self, mock_mute):
        mock_mute.return_value = True
        result = commands.process("mute")
        mock_mute.assert_called_once()
        self.assertIn("toggled mute", result)

    @patch("media_controls.mute_toggle")
    def test_punctuation_in_command(self, mock_mute):
        mock_mute.return_value = True
        result = commands.process("mute!")
        mock_mute.assert_called_once()
        self.assertIn("toggled mute", result)

    def test_unrelated_text_bypasses(self):
        query = "Explain quantum computing in detail."
        result = commands.process(query)
        self.assertEqual(result, query)

    @patch("downloader.download")
    def test_download_direct_url(self, mock_download):
        mock_download.return_value = "FINISHED"
        result = commands.process("download https://youtube.com/watch?v=xyz123")
        mock_download.assert_called_once_with(
            "https://youtube.com/watch?v=xyz123", audio_only=False
        )
        self.assertIn("media download finished successfully", result)

    @patch("downloader.download")
    @patch("pyperclip.paste")
    def test_download_clipboard_fallback(self, mock_paste, mock_download):
        mock_paste.return_value = "https://youtube.com/watch?v=clip123"
        mock_download.return_value = "STARTED_BG"
        result = commands.process("download this song")
        mock_download.assert_called_once_with(
            "https://youtube.com/watch?v=clip123", audio_only=True
        )
        self.assertIn("kicked off the download in the background", result)

    def test_extract_app_name_fillers(self):
        self.assertEqual(commands._extract_app_name("open the chrome"), "chrome")
        self.assertEqual(commands._extract_app_name("open up spotify"), "spotify")
        self.assertEqual(
            commands._extract_app_name("launch the app discord"), "discord"
        )
        self.assertEqual(
            commands._extract_app_name("open up the spotify please"), "spotify"
        )
        self.assertEqual(commands._extract_app_name("open chrome"), "chrome")
        self.assertIsNone(commands._extract_app_name("open up"))
        self.assertIsNone(commands._extract_app_name("open the"))

    @patch("app_controls.open_app")
    def test_open_app_fillers(self, mock_open):
        mock_open.return_value = (True, "Google Chrome")
        result = commands.process("open the chrome")
        mock_open.assert_called_once_with("chrome")
        self.assertIn("opened Google Chrome", result)

    @patch("pyperclip.paste")
    def test_clipboard_empty(self, mock_paste):
        mock_paste.return_value = "   "
        result = commands.process("read clipboard")
        self.assertIn("Tell the user their clipboard is currently empty", result)

    @patch("pyperclip.paste")
    def test_clipboard_with_content(self, mock_paste):
        mock_paste.return_value = "Hello World"
        result = commands.process("check my clipboard")
        self.assertIn(
            "[Here is the text I just copied to my clipboard: Hello World]", result
        )

    @patch("app_controls.force_kill_app")
    def test_kill_app_english(self, mock_kill):
        mock_kill.return_value = True
        result = commands.process("kill chrome")
        mock_kill.assert_called_once_with("chrome")
        self.assertIn("force-killed chrome", result)

    @patch("app_controls.force_kill_app")
    def test_kill_app_force_close(self, mock_kill):
        mock_kill.return_value = True
        result = commands.process("force close the spotify app")
        mock_kill.assert_called_once_with("spotify")
        self.assertIn("force-killed spotify", result)

    @patch("app_controls.force_kill_app")
    def test_kill_app_hinglish_suffix(self, mock_kill):
        mock_kill.return_value = True
        result = commands.process("chrome ko background se hata do")
        mock_kill.assert_called_once_with("chrome")
        self.assertIn("force-killed chrome", result)

    @patch("app_controls.force_kill_app")
    def test_kill_app_hinglish_prefix(self, mock_kill):
        mock_kill.return_value = True
        result = commands.process("background se hata do discord yaar")
        mock_kill.assert_called_once_with("discord")
        self.assertIn("force-killed discord", result)

    @patch("app_controls.close_window")
    @patch("app_controls.is_own_terminal_active")
    def test_close_window_protected_response(self, mock_term, mock_close):
        mock_term.return_value = False
        mock_close.return_value = False
        result = commands.process("close window")
        self.assertIn("protected", result)


if __name__ == "__main__":
    unittest.main()
