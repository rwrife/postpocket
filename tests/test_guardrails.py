import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest

from postpocket import chunker, codec, presets, thread
from postpocket.cli import main


class GuardrailTests(unittest.TestCase):
    def test_sizing_at_header_digit_boundaries(self):
        identifier = "0123456789ab"
        for size in (1, 2000, 2500, 25000):
            data = "A" * size
            posts = chunker.split(data, identifier, 280)
            self.assertTrue(all(len(post) <= 280 for post in posts))
            self.assertEqual(chunker.join("\n".join(posts))[1], data)

    def test_presets_and_custom_limit(self):
        self.assertEqual(presets.resolve("x-free", None), 280)
        self.assertEqual(presets.resolve("bluesky", None), 300)
        self.assertEqual(presets.resolve("custom", 100), 100)
        with self.assertRaises(ValueError):
            presets.resolve("custom", None)

    def test_dry_run_and_refusal_do_not_write(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle = root / "input", root / "bundle"
            source.write_bytes(os.urandom(6000))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(main(["pack", str(source), "--output-dir", str(bundle),
                                       "--platform", "x-free", "--max-posts", "100", "--dry-run"]), 0)
            self.assertIn("posts:", stdout.getvalue())
            self.assertFalse(bundle.exists())
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as error:
                    main(["pack", str(source), "--output-dir", str(bundle), "--limit", "280"])
            self.assertEqual(error.exception.code, 1)
            self.assertIn("exceeding --max-posts 30", stderr.getvalue())
            self.assertFalse(bundle.exists())

    def test_exact_max_post_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle = root / "input", root / "bundle"
            data = os.urandom(1000)
            source.write_bytes(data)
            _, chunks = thread.plan(len(codec.encode(data)), codec.sha256(data)[:12], 280)
            total = chunks + 1
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["pack", str(source), "--output-dir", str(bundle),
                                       "--limit", "280", "--max-posts", str(total)]), 0)
            posts = [line for line in (bundle / "posts.txt").read_text(encoding="utf-8").splitlines()
                     if line.startswith("pp:")]
            self.assertEqual(len(posts), chunks)
            self.assertTrue(all(len(post) <= 280 for post in posts))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    main(["pack", str(source), "--output-dir", str(root / "rejected"),
                          "--limit", "280", "--max-posts", str(total - 1)])
            self.assertFalse((root / "rejected").exists())
