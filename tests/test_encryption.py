import base64
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from postpocket import codec
from postpocket.bundle import pack, unpack
from postpocket.cli import main


@unittest.skipUnless(importlib.util.find_spec("cryptography"), "encryption extra is required")
class EncryptionTests(unittest.TestCase):
    def test_round_trip_wrong_password_and_manifest_tampering(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle, output = root / "caf\N{LATIN SMALL LETTER E WITH ACUTE}.bin", root / "bundle", root / "out"
            data = os.urandom(2048)
            source.write_bytes(data)
            with contextlib.redirect_stdout(io.StringIO()):
                pack(source, bundle, password="test-passphrase", method="lzma")
            metadata_path = bundle / "manifest.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            self.assertTrue(metadata["encrypted"])
            self.assertEqual(metadata["kdf"]["name"], "scrypt")
            self.assertNotEqual(metadata["sha256"], codec.sha256(data))
            self.assertNotIn("test-passphrase", metadata_path.read_text(encoding="utf-8"))
            posts = bundle / "posts.txt"
            with self.assertRaisesRegex(ValueError, "incorrect password"):
                unpack(posts, output, password="wrong")
            self.assertFalse(output.exists())
            output.write_bytes(b"existing")
            with self.assertRaisesRegex(ValueError, "incorrect password"):
                unpack(posts, output, password="wrong")
            self.assertEqual(output.read_bytes(), b"existing")
            unpack(posts, output, password="test-passphrase")
            self.assertEqual(output.read_bytes(), data)

            metadata["name"] = "tampered.bin"
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "incorrect password or corrupted"):
                unpack(posts, root / "tampered", password="test-passphrase")
            self.assertFalse((root / "tampered").exists())
            metadata["kdf"]["n"] = 2 ** 30
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported encryption parameters"):
                unpack(posts, root / "bad-kdf", password="test-passphrase")

    def test_browser_parity_and_bad_password(self):
        if not shutil.which("node"):
            self.skipTest("Node.js is required for browser parity")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle = root / "caf\N{LATIN SMALL LETTER E WITH ACUTE}.bin", root / "bundle"
            data = b"private\x00contents"
            source.write_bytes(data)
            with contextlib.redirect_stdout(io.StringIO()):
                pack(source, bundle, password="p\N{LATIN SMALL LETTER A WITH DIAERESIS}ss\N{LOCK}", method="lzma")
            runner = Path(__file__).with_name("browser_decoder_check.js")
            args = ["node", str(runner), str(bundle / "decoder.html"), str(bundle / "posts.txt"),
                    str(bundle / "manifest.json")]
            env = dict(os.environ, POSTPOCKET_TEST_PASSWORD="p\N{LATIN SMALL LETTER A WITH DIAERESIS}ss\N{LOCK}")
            result = subprocess.run(args, capture_output=True, text=True, env=env, check=True)
            self.assertEqual(base64.b64decode(result.stdout), data)
            env["POSTPOCKET_TEST_PASSWORD"] = "wrong"
            result = subprocess.run(args, capture_output=True, text=True, env=env, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Incorrect passphrase", result.stderr)

    def test_verify_requires_password(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle = root / "input", root / "bundle"
            source.write_bytes(b"private")
            with contextlib.redirect_stdout(io.StringIO()):
                pack(source, bundle, password="test-passphrase")
            posts = bundle / "posts.txt"
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["verify", str(posts)]), 1)
            with patch("getpass.getpass", return_value="test-passphrase"), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["verify", str(posts), "--password"]), 0)

    def test_password_confirmation_prevents_writes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle = root / "input", root / "bundle"
            source.write_bytes(b"private")
            with patch("getpass.getpass", side_effect=["first", "different"]):
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                    main(["pack", str(source), "--output-dir", str(bundle), "--password"])
            self.assertEqual(error.exception.code, 1)
            self.assertFalse(bundle.exists())
