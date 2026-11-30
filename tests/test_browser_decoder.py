import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from postpocket.bundle import pack, unpack


@unittest.skipUnless(shutil.which("node"), "Node.js is required for browser decoder parity")
class BrowserDecoderTests(unittest.TestCase):
    def test_browser_parity_and_corruption(self):
        runner = Path(__file__).with_name("browser_decoder_check.js")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle, output = root / "input.bin", root / "bundle", root / "output.bin"
            data = os.urandom(60000)
            source.write_bytes(data)
            pack(source, bundle)
            posts = bundle / "posts.txt"
            lines = posts.read_text(encoding="utf-8").splitlines()
            posts.write_text("\n".join(reversed(lines)), encoding="utf-8")
            unpack(posts, output)
            command = ["node", str(runner), str(bundle / "decoder.html"), str(posts),
                       str(bundle / "manifest.json")]
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertEqual(base64.b64decode(result.stdout), output.read_bytes())
            self.assertEqual(output.read_bytes(), data)

            posts.write_text("\n".join(lines[:-1]), encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Missing posts", result.stderr)

            posts.write_text("\n".join(lines), encoding="utf-8")
            manifest_path = bundle / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["sha256"] = "0" * 64
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("integrity", result.stderr)
