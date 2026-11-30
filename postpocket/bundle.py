"""Create and rebuild bundles."""

import json
import sys
from importlib.resources import files
from pathlib import Path

from . import archive, chunker, codec, manifest, thread


def pack(source: Path, destination: Path, *, limit: int = 25000, max_posts: int = 30,
         dry_run: bool = False, method: str = "gzip", stdout: bool = False) -> None:
    if max_posts < 1:
        raise ValueError("maximum post count must be positive")
    is_directory = source.is_dir()
    data = archive.archive_directory(source) if is_directory else source.read_bytes()
    encoded = codec.encode(data, method)
    identifier = codec.sha256(data)[:12]
    _, chunks = thread.plan(len(encoded), identifier, limit)
    total = chunks + 1
    print(f"Input: {len(data)} bytes; encoded: {len(encoded)} characters; "
          f"posts: {total}; limit: {limit} characters per post", file=sys.stderr if stdout else sys.stdout)
    if total > max_posts:
        raise ValueError(f"requires {total} posts, exceeding --max-posts {max_posts}; "
                         "increase the limit or use a smaller file")
    if dry_run:
        return
    posts = thread.render(encoded, identifier, limit)
    name = source.resolve().name if is_directory else source.name
    metadata = manifest.build(name, data, chunks, method, kind="dir" if is_directory else "file")
    destination.mkdir(parents=True, exist_ok=True)
    formatted = "\n\n---\n\n".join(posts) + "\n"
    if not stdout:
        (destination / "posts.txt").write_text(formatted, encoding="utf-8")
    (destination / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    templates = files("postpocket").joinpath("templates")
    html = templates.joinpath("decoder.html").read_text(encoding="utf-8")
    library = templates.joinpath("fflate.js").read_text(encoding="utf-8")
    license_text = templates.joinpath("fflate-LICENSE.txt").read_text(encoding="utf-8")
    html = html.replace("/* FFLATE_LICENSE */", license_text.replace("*/", "* /"))
    html = html.replace("/* FFLATE_SOURCE */", library)
    lzma_library = templates.joinpath("lzma.js").read_text(encoding="utf-8")
    lzma_license = templates.joinpath("lzma-LICENSE.txt").read_text(encoding="utf-8")
    html = html.replace("/* LZMA_LICENSE */", lzma_license.replace("*/", "* /"))
    html = html.replace("/* LZMA_SOURCE */", lzma_library)
    (destination / "decoder.html").write_text(html, encoding="utf-8")
    if stdout:
        sys.stdout.write(formatted)


def unpack(posts_path: Path, output: Path) -> None:
    metadata = manifest.parse((posts_path.parent / "manifest.json").read_text(encoding="utf-8"))
    identifier, encoded, total = chunker.join(posts_path.read_text(encoding="utf-8"))
    data = codec.decode(encoded, metadata["codec"])
    manifest.verify(metadata, identifier, total, data)
    output.write_bytes(data)
