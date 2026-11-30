"""Create and rebuild bundles."""

import json
from importlib.resources import files
from pathlib import Path

from . import chunker, codec, manifest


def pack(source: Path, destination: Path) -> None:
    data = source.read_bytes()
    posts = chunker.split(codec.encode(data), codec.sha256(data)[:12])
    metadata = manifest.build(source.name, data, len(posts))
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "posts.txt").write_text("\n".join(posts) + "\n", encoding="utf-8")
    (destination / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    templates = files("postpocket").joinpath("templates")
    html = templates.joinpath("decoder.html").read_text(encoding="utf-8")
    library = templates.joinpath("fflate.js").read_text(encoding="utf-8")
    license_text = templates.joinpath("fflate-LICENSE.txt").read_text(encoding="utf-8")
    html = html.replace("/* FFLATE_LICENSE */", license_text.replace("*/", "* /"))
    html = html.replace("/* FFLATE_SOURCE */", library)
    (destination / "decoder.html").write_text(html, encoding="utf-8")


def unpack(posts_path: Path, output: Path) -> None:
    metadata = manifest.parse((posts_path.parent / "manifest.json").read_text(encoding="utf-8"))
    identifier, encoded, total = chunker.join(posts_path.read_text(encoding="utf-8"))
    data = codec.decode(encoded)
    manifest.verify(metadata, identifier, total, data)
    output.write_bytes(data)
