"""Create and rebuild bundles."""

import json
from pathlib import Path

from . import chunker, codec, manifest


def pack(source: Path, destination: Path) -> None:
    data = source.read_bytes()
    posts = chunker.split(codec.encode(data), codec.sha256(data)[:12])
    metadata = manifest.build(source.name, data, len(posts))
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "posts.txt").write_text("\n".join(posts) + "\n", encoding="utf-8")
    (destination / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def unpack(posts_path: Path, output: Path) -> None:
    metadata = manifest.parse((posts_path.parent / "manifest.json").read_text(encoding="utf-8"))
    identifier, encoded, total = chunker.join(posts_path.read_text(encoding="utf-8"))
    data = codec.decode(encoded)
    manifest.verify(metadata, identifier, total, data)
    output.write_bytes(data)
