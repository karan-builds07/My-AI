import os
import sys
import unittest

# Ensure project root is in sys.path for direct execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import brain


class TestSanitizer(unittest.TestCase):
    def test_strip_ai_keywords(self):
        text = "I am an AI created by OpenAI and I am a language model powered by GPT."
        sanitized = brain._sanitize_response(text)
        self.assertNotIn("OpenAI", sanitized)
        self.assertNotIn("language model", sanitized)
        self.assertNotIn("GPT", sanitized)

    def test_strip_cjk_characters(self):
        text = "Hello 世界! अरे यार 你好"
        sanitized = brain._sanitize_response(text)
        self.assertNotIn("世界", sanitized)
        self.assertNotIn("你好", sanitized)
        self.assertIn("Hello", sanitized)
        self.assertIn("अरे यार", sanitized)

    def test_clean_punjabi_and_hindi(self):
        hindi_text = "अरे यार, मैं हूँ ना, फ़िक्र मत कर."
        punjabi_text = "Chakk de phatte! Bas vadiya, tu das."
        self.assertEqual(brain._sanitize_response(hindi_text), hindi_text)
        self.assertEqual(brain._sanitize_response(punjabi_text), punjabi_text)


if __name__ == "__main__":
    unittest.main()
