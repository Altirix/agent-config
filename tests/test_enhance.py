"""Small stdlib checks for lib/enhance.py. Run: python3 tests/test_enhance.py"""
import http.server
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "lib"))
import enhance  # noqa: E402

BIN = str(ROOT / "bin" / "enhance-prompt")
LONG = "please fix the login bug in the auth module " * 2


def serve(handler_cls):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/v1"


class Drip(http.server.BaseHTTPRequestHandler):
    """Sends one byte every 0.2s: each socket read succeeds, the total never ends."""

    def log_message(self, *a):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", 0)))
        self.send_response(200)
        self.send_header("Content-Length", "100000")
        self.end_headers()
        try:
            for _ in range(1000):
                self.wfile.write(b" ")
                self.wfile.flush()
                time.sleep(0.2)
        except OSError:
            pass


def reply_handler(text, seen=None):
    class R(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length", 0)))
            if seen is not None:
                seen.append(self.path)
            if text == "REDIRECT":
                self.send_response(307)
                self.send_header("Location", "http://127.0.0.1:1/x")
                self.end_headers()
                return
            import json
            b = json.dumps({"choices": [{"message": {"content": text}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    return R


def set_rewrite(url, **extra):
    for k in list(os.environ):
        if k.startswith("AGENT_CONFIG_"):
            del os.environ[k]
    os.environ["AGENT_CONFIG_REWRITE_URL"] = url
    os.environ["AGENT_CONFIG_REWRITE_MODEL"] = "m"
    for k, v in extra.items():
        os.environ["AGENT_CONFIG_" + k] = v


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

    def test_deadline_cli_and_lib(self):
        srv, url = serve(Drip)
        self.addCleanup(srv.shutdown)
        set_rewrite(url, REWRITE_TIMEOUT="1")
        t = time.monotonic()
        self.assertIsNone(enhance.rewrite(LONG))
        self.assertLess(time.monotonic() - t, 2.5)
        env = dict(os.environ)
        t = time.monotonic()
        r = subprocess.run([BIN, "--prompt", LONG], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertLess(time.monotonic() - t, 3.5)
        self.assertEqual(r.stdout.strip(), LONG.strip())

    def test_max_chars(self):
        set_rewrite("http://127.0.0.1:1/v1", REWRITE_MAX_CHARS="100")
        self.assertTrue(enhance.should_rewrite("x" * 100))
        self.assertFalse(enhance.should_rewrite("x" * 101))
        os.environ.pop("AGENT_CONFIG_REWRITE_MAX_CHARS")
        self.assertTrue(enhance.should_rewrite("x" * 4000))
        self.assertFalse(enhance.should_rewrite("x" * 4001))

    def test_reply_cap_and_label(self):
        srv, url = serve(reply_handler("y" * 5000))
        self.addCleanup(srv.shutdown)
        set_rewrite(url)
        self.assertEqual(len(enhance.rewrite(LONG)), 2000)
        extra = enhance.build_extra(LONG)
        self.assertTrue(extra.startswith("Possible clarification of the user's request (generated, may be wrong):"))

    def test_oversize_reply_rejected(self):
        srv, url = serve(reply_handler("z" * 100000))
        self.addCleanup(srv.shutdown)
        set_rewrite(url)
        self.assertIsNone(enhance.rewrite(LONG))

    def test_no_redirect(self):
        seen = []
        srv, url = serve(reply_handler("REDIRECT", seen))
        self.addCleanup(srv.shutdown)
        set_rewrite(url, REWRITE_KEY="secret")
        self.assertIsNone(enhance.rewrite(LONG))
        self.assertEqual(len(seen), 1)

    def test_cli_bad_args_exit_zero(self):
        for args in (["--bogus"], ["--format", "xml"], ["--prompt"], ["--help"]):
            r = subprocess.run([BIN, *args], input="", capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, args)

    def test_cli_surrogate(self):
        r = subprocess.run([BIN, "--prompt", "bad \udcff text"], capture_output=True)
        self.assertEqual(r.returncode, 0)

    def test_cli_bad_stdin_bytes(self):
        r = subprocess.run([BIN, "--text"], input=b"\xff\xfe", capture_output=True)
        self.assertEqual(r.returncode, 0)

    def test_find_root_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["AGENT_CONFIG_DIR"] = d
            self.addCleanup(os.environ.pop, "AGENT_CONFIG_DIR", None)
            self.assertEqual(enhance.find_root(), ROOT)
            (Path(d) / "prompt").mkdir()
            self.assertEqual(enhance.find_root(), Path(d))
            r = subprocess.run([BIN, "--prompt", "hi"], env={**os.environ, "AGENT_CONFIG_DIR": "/nonexistent"},
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
