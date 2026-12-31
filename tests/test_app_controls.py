import os
import sys
import unittest
from unittest.mock import patch

# Ensure project root is in sys.path for direct execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app_controls


class TestAppControls(unittest.TestCase):
    def test_rank_match_exact(self):
        match = app_controls._rank_match("vscode")
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match[1], "VS Code")

    def test_rank_match_prefix(self):
        match = app_controls._rank_match("visual studio code")
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match[1], "VS Code")

    def test_rank_match_contains(self):
        match = app_controls._rank_match("calc")
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match[1], "Calculator")

    def test_invalid_app_name_rejected(self):
        success, _name = app_controls.open_app("rm -rf /; echo hack")
        self.assertFalse(success)

    @patch("app_controls.user32")
    def test_is_own_terminal_active_by_pid(self, mock_user32):
        mock_user32.GetForegroundWindow.return_value = 12345

        def fake_get_pid(hwnd, byref_pid):
            byref_pid._obj.value = os.getpid()
            return 1

        mock_user32.GetWindowThreadProcessId.side_effect = fake_get_pid
        self.assertTrue(app_controls.is_own_terminal_active())

    @patch("app_controls.user32")
    def test_is_own_terminal_active_different_window(self, mock_user32):
        mock_user32.GetForegroundWindow.return_value = 99999

        def fake_get_pid(hwnd, byref_pid):
            byref_pid._obj.value = 99999  # Different PID
            return 1

        mock_user32.GetWindowThreadProcessId.side_effect = fake_get_pid
        mock_user32.GetWindowTextLengthW.return_value = 6

        def fake_get_text(hwnd, buf, max_len):
            buf.value = "Chrome"
            return 6

        mock_user32.GetWindowTextW.side_effect = fake_get_text
        self.assertFalse(app_controls.is_own_terminal_active())

    @patch("app_controls.get_active_window_title")
    def test_close_window_protected(self, mock_title):
        for title in [
            "Antigravity - project",
            "Python 3.10",
            "Gojo Assistant",
            "Windows PowerShell",
        ]:
            mock_title.return_value = title
            self.assertFalse(app_controls.close_window())

    @patch("app_controls.get_active_window_title")
    @patch("app_controls.user32.keybd_event")
    def test_close_window_allowed(self, mock_keybd, mock_title):
        mock_title.return_value = "Google Chrome"
        self.assertTrue(app_controls.close_window())
        self.assertGreater(mock_keybd.call_count, 0)

    @patch("subprocess.run")
    def test_force_kill_app_success(self, mock_run):
        mock_run.return_value.returncode = 0
        self.assertTrue(app_controls.force_kill_app("chrome"))
        mock_run.assert_called_once()
        cmd = mock_run.call_args[0][0]
        self.assertEqual(cmd, ["taskkill", "/F", "/IM", "chrome.exe", "/T"])

    def test_force_kill_app_protected(self):
        self.assertFalse(app_controls.force_kill_app("antigravity"))
        self.assertFalse(app_controls.force_kill_app("python"))
        self.assertFalse(app_controls.force_kill_app("gojo"))

    @patch("app_controls._resolve_app")
    @patch("app_controls._search_start_apps")
    @patch("subprocess.Popen")
    def test_open_app_powershell_fallback(self, mock_popen, mock_search, mock_resolve):
        mock_resolve.return_value = None
        mock_search.return_value = "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"

        success, _name = app_controls.open_app("customcalc")
        self.assertTrue(success)
        mock_search.assert_called_once_with("customcalc")
        mock_popen.assert_called_once_with(
            [
                "explorer.exe",
                "shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App",
            ],
        )


if __name__ == "__main__":
    unittest.main()
