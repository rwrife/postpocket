"""Create and rebuild bundles."""

import json
from importlib.resources import files
from pathlib import Path

from . import chunker, codec, manifest


def pack(source: Path, destination: Path, *, limit: int = 25000, max_posts: int = 30,
         dry_run: bool = False) -> None:
    if max_posts < 1:
        raise ValueError("maximum post count must be positive")
    data = source.read_bytes()
    encoded = codec.encode(data)
    identifier = codec.sha256(data)[:12]
    _, total = chunker.plan(len(encoded), identifier, limit)
    print(f"Input: {len(data)} bytes; encoded: {len(encoded)} characters; "
          f"posts: {total}; limit: {limit} characters per post")
    if total > max_posts:
        raise ValueError(f"requires {total} posts, exceeding --max-posts {max_posts}; "
                         "increase the limit or use a smaller file")
    if dry_run:
        return
    posts = chunker.split(encoded, identifier, limit)
    metadata = manifest.build(source.name, data, total)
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
