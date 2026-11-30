import contextlib
import io
import json
import os
import base64
from pathlib import Path
import tempfile
import unittest

from postpocket import chunker, codec
from postpocket.cli import main


class RoundTripTests(unittest.TestCase):
    def test_round_trip_random_bytes_and_empty_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle, output = root / "input.bin", root / "bundle", root / "output.bin"
            for data in (b"", os.urandom(60000)):
                source.write_bytes(data)
                self.assertEqual(main(["pack", str(source), "--output-dir", str(bundle)]), 0)
                posts = [line for line in (bundle / "posts.txt").read_text(encoding="utf-8").splitlines()
                         if line.startswith("pp:")]
                self.assertTrue(all(len(line) <= 25000 for line in posts))
                (bundle / "posts.txt").write_text("\n".join(reversed(posts)), encoding="utf-8")
                self.assertEqual(main(["unpack", str(bundle / "posts.txt"), "-o", str(output)]), 0)
                self.assertEqual(output.read_bytes(), data)

    def test_missing_duplicate_and_bad_chunks_are_rejected(self):
        lines = chunker.split(codec.encode(os.urandom(300)), "0123456789ab", 80)
        for posts in (lines[1:], lines + lines[:1], [lines[0] + "="] + lines[1:]):
            with self.subTest(posts=posts), self.assertRaises(ValueError):
                chunker.join("\n".join(posts))

    def test_bad_compressed_data_is_rejected(self):
        invalid = base64.urlsafe_b64encode(b"not gzip").decode("ascii").rstrip("=")
        with self.assertRaises(ValueError):
            codec.decode(invalid)

    def test_bad_manifest_does_not_write_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle, output = root / "input", root / "bundle", root / "out"
            source.write_bytes(b"important")
            main(["pack", str(source), "--output-dir", str(bundle)])
            manifest_path = bundle / "manifest.json"
            metadata = json.loads(manifest_path.read_text(encoding="utf-8"))
            metadata["sha256"] = "0" * 64
            manifest_path.write_text(json.dumps(metadata), encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                main(["unpack", str(bundle / "posts.txt"), "-o", str(output)])
            self.assertEqual(error.exception.code, 1)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
