import os
import sys
import unittest
from unittest.mock import patch

# Ensure project root is in sys.path for direct execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import tools


class TestTools(unittest.TestCase):
    def test_tool_definitions_schema(self):
        self.assertGreater(len(tools.TOOL_DEFINITIONS), 0)
        for t in tools.TOOL_DEFINITIONS:
            self.assertEqual(t.get("type"), "function")
            fn = t.get("function", {})
            self.assertIn("name", fn)
            self.assertIn("description", fn)
            self.assertIn("parameters", fn)

    @patch("system_utils.lock_screen")
    def test_execute_lock_screen(self, mock_lock):
        mock_lock.return_value = True
        success, msg = tools.execute_tool("lock_screen", {"delay_seconds": 10})
        self.assertTrue(success)
        mock_lock.assert_called_once_with(delay=10)
        self.assertIn("10 seconds", msg)

    @patch("media_controls.volume_up")
    def test_execute_control_media(self, mock_vol):
        mock_vol.return_value = True
        success, msg = tools.execute_tool(
            "control_media", {"action": "volume_up", "steps": 3}
        )
        self.assertTrue(success)
        mock_vol.assert_called_once_with(steps=3)
        self.assertIn("Volume increased", msg)

    @patch("screen_utils.take_screenshot")
    def test_execute_take_screenshot(self, mock_shot):
        mock_shot.return_value = (True, "screenshot_test.png")
        success, msg = tools.execute_tool("take_screenshot", {})
        self.assertTrue(success)
        self.assertIn("screenshot_test.png", msg)

    def test_execute_unknown_tool(self):
        success, msg = tools.execute_tool("non_existent_tool", {})
        self.assertFalse(success)
        self.assertIn("Unknown tool", msg)


if __name__ == "__main__":
    unittest.main()
