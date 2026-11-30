import base64
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest

from postpocket.bundle import pack, unpack


class FolderTests(unittest.TestCase):
    def test_nested_directory_round_trip_and_browser_name(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "folder"
            (source / "nested").mkdir(parents=True)
            (source / "nested" / "file.bin").write_bytes(b"hello\x00world")
            (source / "empty").mkdir()
            bundle, output = root / "bundle", root / "result.tar"
            pack(source, bundle)
            manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual((manifest["type"], manifest["archive"]), ("dir", "tar"))
            unpack(bundle / "posts.txt", output)
            with tarfile.open(fileobj=io.BytesIO(output.read_bytes()), mode="r:") as tar:
                self.assertEqual(tar.extractfile("folder/nested/file.bin").read(), b"hello\x00world")
                self.assertTrue(tar.getmember("folder/empty").isdir())
                self.assertTrue(all(not name.startswith("/") for name in tar.getnames()))
            if shutil.which("node"):
                runner = Path(__file__).with_name("browser_decoder_check.js")
                args = ["node", str(runner), str(bundle / "decoder.html"), str(bundle / "posts.txt"),
                        str(bundle / "manifest.json"), "--name"]
                result = subprocess.run(args, capture_output=True, text=True, check=True)
                self.assertEqual(result.stdout, "folder.tar")
                result = subprocess.run(args[:-1], capture_output=True, text=True, check=True)
                self.assertEqual(base64.b64decode(result.stdout), output.read_bytes())

    def test_legacy_file_manifest_is_still_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, bundle, output = root / "input", root / "bundle", root / "output"
            source.write_bytes(b"legacy")
            pack(source, bundle)
            manifest_path = bundle / "manifest.json"
            metadata = json.loads(manifest_path.read_text(encoding="utf-8"))
            del metadata["type"]
            manifest_path.write_text(json.dumps(metadata), encoding="utf-8")
            unpack(bundle / "posts.txt", output)
            self.assertEqual(output.read_bytes(), b"legacy")
