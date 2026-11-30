import base64
import contextlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from postpocket import data_url
from postpocket.cli import main


class DataUrlTests(unittest.TestCase):
    def test_round_trip_in_browser_script(self):
        if not shutil.which("node"):
            self.skipTest("Node.js is required for browser parity")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, html = root / "input.bin", root / "page.html"
            data = os.urandom(5000)
            source.write_bytes(data)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(main(["pack", str(source), "--mode", "data-url"]), 0)
            url = stdout.getvalue().strip()
            self.assertTrue(url.startswith(data_url.PREFIX))
            html.write_bytes(base64.b64decode(url[len(data_url.PREFIX):], validate=True))
            runner = Path(__file__).with_name("data_url_check.js")
            result = subprocess.run(["node", str(runner), str(html)], capture_output=True, text=True, check=True)
            self.assertEqual(base64.b64decode(result.stdout), data)
            self.assertFalse((root / "bundle").exists())
            page = html.read_text(encoding="utf-8")
            match = re.search(r'const payload = "([^"]+)";', page)
            compressed = bytearray(base64.b64decode(match.group(1)))
            compressed[-8] ^= 1
            damaged = base64.b64encode(compressed).decode("ascii")
            html.write_text(page.replace(match.group(1), damaged), encoding="utf-8")
            result = subprocess.run(["node", str(runner), str(html)], capture_output=True, text=True, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unable to decode", result.stderr)

    def test_exact_url_limit_and_oversize_report(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "input"
            source.write_bytes(b"small")
            url = data_url.create(source)
            with patch.object(data_url, "MAX_URL_LENGTH", len(url)):
                self.assertEqual(data_url.create(source), url)
            with patch.object(data_url, "MAX_URL_LENGTH", len(url) - 1):
                with self.assertRaisesRegex(ValueError, f"{len(url)} characters"):
                    data_url.create(source)
            source.write_bytes(os.urandom(150000))
            with self.assertRaisesRegex(ValueError, "maximum is 200000"):
                data_url.create(source)

    def test_filename_is_safe_in_inline_script_and_thread_flags_rejected(self):
        self.assertNotIn("<", data_url._literal("</script><script>"))
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "input"
            source.write_bytes(b"data")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                main(["pack", str(source), "--mode", "data-url", "--limit", "280"])
            self.assertEqual(error.exception.code, 1)
            with patch("getpass.getpass") as prompt, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    main(["pack", str(source), "--mode", "data-url", "--password"])
            prompt.assert_not_called()
