"""Small stdlib checks for lib/enhance.py. Run: python3 tests/test_enhance.py"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "lib"))
import enhance  # noqa: E402


class T(unittest.TestCase):
    def test_strip_comments(self):
        self.assertEqual(enhance.strip_comments("<!-- x -->\n"), "")
        self.assertEqual(enhance.strip_comments("a <!-- x --> b"), "a  b")

    def test_no_rewrite_without_env(self):
        for k in ("AGENT_CONFIG_REWRITE_URL", "AGENT_CONFIG_REWRITE_MODEL"):
            os.environ.pop(k, None)
        self.assertFalse(enhance.should_rewrite("x" * 200))

    def test_raw_and_short(self):
        os.environ["AGENT_CONFIG_REWRITE_URL"] = "http://127.0.0.1:1/v1"
        os.environ["AGENT_CONFIG_REWRITE_MODEL"] = "m"
        self.assertFalse(enhance.should_rewrite("!raw " + "x" * 200))
        self.assertFalse(enhance.should_rewrite("short"))
        self.assertTrue(enhance.should_rewrite("x" * 200))

    def test_fallback_on_closed_port(self):
        os.environ["AGENT_CONFIG_REWRITE_URL"] = "http://127.0.0.1:1/v1"
        os.environ["AGENT_CONFIG_REWRITE_MODEL"] = "m"
        self.assertIsNone(enhance.rewrite("x" * 100))

    def test_additions_appended(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "prompt").mkdir()
            (Path(d) / "prompt" / "additions.md").write_text("Be brief.\n")
            for k in ("AGENT_CONFIG_REWRITE_URL", "AGENT_CONFIG_REWRITE_MODEL"):
                os.environ.pop(k, None)
            self.assertEqual(enhance.enhance_text("hi", Path(d)), "hi\n\nBe brief.")


if __name__ == "__main__":
    unittest.main()
