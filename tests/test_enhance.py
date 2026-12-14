"""Small stdlib checks for lib/enhance.py. Run: python3 tests/test_enhance.py"""
import asyncio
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

sys.path.insert(0, str(ROOT / "adapters" / "litellm"))
import agent_config_hook as hook  # noqa: E402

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

    def test_deadline_hook(self):
        srv, url = serve(Drip)
        self.addCleanup(srv.shutdown)
        set_rewrite(url, REWRITE_TIMEOUT="1")
        data = {"messages": [{"role": "user", "content": LONG}]}
        t = time.monotonic()
        out = asyncio.run(hook.proxy_handler_instance.async_pre_call_hook(None, None, data, "acompletion"))
        self.assertLess(time.monotonic() - t, 3.0)
        self.assertEqual(out["messages"][0]["content"], LONG)

    def test_hook_wait_for_guard(self):
        # Even if build_extra ignores its own deadline, the hook returns.
        set_rewrite("http://127.0.0.1:1/v1", REWRITE_TIMEOUT="0.5")
        orig = enhance.build_extra
        enhance.build_extra = lambda text, root=None: time.sleep(3) or "LATE"
        self.addCleanup(setattr, enhance, "build_extra", orig)
        data = {"messages": [{"role": "user", "content": "hi"}]}

        async def timed():
            # Time inside the loop: asyncio.run() would also wait for the stuck worker thread on exit.
            t = time.monotonic()
            await hook.proxy_handler_instance.async_pre_call_hook(None, None, data, "acompletion")
            return time.monotonic() - t

        self.assertLess(asyncio.run(timed()), 2.5)
        self.assertNotIn("LATE", str(data))

    def test_max_chars(self):
        set_rewrite("http://127.0.0.1:1/v1", REWRITE_MAX_CHARS="100")
        self.assertTrue(enhance.should_rewrite("x" * 100))
        self.assertFalse(enhance.should_rewrite("x" * 101))
        os.environ.pop("AGENT_CONFIG_REWRITE_MAX_CHARS")
        self.assertTrue(enhance.should_rewrite("x" * 4000))
        self.assertFalse(enhance.should_rewrite("x" * 4001))

    def test_hook_skips_injected_blocks(self):
        sent = []
        orig = enhance.build_extra
        enhance.build_extra = lambda text, root=None: sent.append(text) or "EXTRA"
        self.addCleanup(setattr, enhance, "build_extra", orig)
        content = [
            {"type": "text", "text": "<system-reminder>\nstuff\n</system-reminder>"},
            {"type": "text", "text": "<ide_opened_file>a.py</ide_opened_file>"},
            {"type": "text", "text": "fix the bug"},
        ]
        data = {"messages": [{"role": "user", "content": content}]}
        asyncio.run(hook.proxy_handler_instance.async_pre_call_hook(None, None, data, "anthropic_messages"))
        self.assertEqual(sent, ["fix the bug"])
        self.assertEqual(content[-1], {"type": "text", "text": "EXTRA"})
        # Only injected blocks: additions still append, rewrite input is empty.
        sent.clear()
        data = {"messages": [{"role": "user", "content": [content[0]]}]}
        asyncio.run(hook.proxy_handler_instance.async_pre_call_hook(None, None, data, "anthropic_messages"))
        self.assertEqual(sent, [""])
        self.assertEqual(data["messages"][0]["content"][-1]["text"], "EXTRA")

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
