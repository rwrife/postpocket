import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from postpocket.bundle import pack
from postpocket.cli import main


class VerifyTests(unittest.TestCase):
    def run_verify(self, path):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(["verify", str(path)])
        return status, stdout.getvalue(), stderr.getvalue()

    def test_missing_duplicates_and_bad_base64(self):
        with tempfile.TemporaryDirectory() as temp:
            posts = Path(temp) / "posts.txt"
            posts.write_text("pp:0123456789ab:1/4:AAAA\n"
                             "pp:0123456789ab:1/4:AAAA\n"
                             "pp:0123456789ab:4/4:bad!\n", encoding="utf-8")
            status, _, error = self.run_verify(posts)
            self.assertEqual(status, 1)
            self.assertIn("duplicate sequence 1", error)
            self.assertIn("missing sequence numbers: 2-3", error)
            self.assertIn("chunk count mismatch: expected 4, found 2", error)
            self.assertIn("bad base64url", error)

    def test_no_manifest_reports_limited_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            posts = Path(temp) / "posts.txt"
            posts.write_text("pp:0123456789ab:1/1:AQ\n", encoding="utf-8")
            status, output, _ = self.run_verify(posts)
            self.assertEqual(status, 0)
            self.assertIn("no manifest; SHA-256 not checked", output)
            posts.write_text("pp:0123456789ab:1/1:A\n", encoding="utf-8")
            status, _, error = self.run_verify(posts)
            self.assertEqual(status, 1)
            self.assertIn("bad base64url", error)

    def test_manifest_integrity_and_bad_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle = root / "input", root / "bundle"
            source.write_bytes(os.urandom(500))
            with contextlib.redirect_stdout(io.StringIO()):
                pack(source, bundle)
            posts, metadata_path = bundle / "posts.txt", bundle / "manifest.json"
            status, output, _ = self.run_verify(posts)
            self.assertEqual(status, 0)
            self.assertIn("SHA-256 verified", output)
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata["sha256"] = "0" * 64
            metadata["chunks"] += 1
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            status, _, error = self.run_verify(posts)
            self.assertEqual(status, 1)
            self.assertIn("integrity check failed", error)
            self.assertIn("manifest SHA-256 does not match", error)
            self.assertIn("manifest chunk count", error)
            metadata_path.write_text("{broken", encoding="utf-8")
            status, _, error = self.run_verify(posts)
            self.assertEqual(status, 1)
            self.assertIn("invalid manifest JSON", error)
