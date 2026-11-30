import base64
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from postpocket.cli import main


class CodecTests(unittest.TestCase):
    def test_codecs_and_stdout_round_trip(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "input.bin"
            data = b"\xc0\x80 text \xf0\x9f\x8c\x8d" + os.urandom(5000)
            source.write_bytes(data)
            for method in ("gzip", "lzma"):
                bundle, output = root / method, root / (method + ".out")
                stdout, stderr = io.StringIO(), io.StringIO()
                with self.subTest(method=method), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    self.assertEqual(main(["pack", str(source), "--output-dir", str(bundle),
                                           "--codec", method, "--stdout", "--limit", "500",
                                           "--max-posts", "100"]), 0)
                    self.assertIn("posts:", stderr.getvalue())
                    self.assertNotIn("Input:", stdout.getvalue())
                    self.assertIn("\n\n---\n\n", stdout.getvalue())
                    posts = bundle / "posts.txt"
                    posts.write_text(stdout.getvalue(), encoding="utf-8")
                    self.assertEqual(json.loads((bundle / "manifest.json").read_text())["codec"], method)
                    self.assertEqual(main(["unpack", str(posts), "-o", str(output)]), 0)
                    self.assertEqual(output.read_bytes(), data)
                    if shutil.which("node"):
                        runner = Path(__file__).with_name("browser_decoder_check.js")
                        result = subprocess.run(["node", str(runner), str(bundle / "decoder.html"),
                                                 str(posts), str(bundle / "manifest.json")],
                                                capture_output=True, text=True, check=True)
                        self.assertEqual(base64.b64decode(result.stdout), data)
