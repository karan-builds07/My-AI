import os
import sys
import unittest

# Ensure project root is in sys.path for direct execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import mouth
from config import VOICE_EN, VOICE_HI


class TestMouth(unittest.TestCase):
    def test_slang_replacement(self):
        text = "lol that was funny btw idk what happened wtf"
        processed = mouth.fix_slang_pronunciation(text)
        self.assertIn("lawl", processed)
        self.assertIn("by the way", processed)
        self.assertIn("I don't know", processed)
        self.assertIn("what the fuck", processed)
        self.assertNotIn("lol", processed)
        self.assertNotIn("btw", processed)
        self.assertNotIn("idk", processed)
        self.assertNotIn("wtf", processed)

    def test_voice_selection_hindi(self):
        hindi_text = "अरे यार, मैं हूँ ना"
        self.assertEqual(mouth._pick_voice(hindi_text), VOICE_HI)

    def test_voice_selection_english(self):
        english_text = "Yo Karan, what is good?"
        self.assertEqual(mouth._pick_voice(english_text), VOICE_EN)


if __name__ == "__main__":
    unittest.main()
