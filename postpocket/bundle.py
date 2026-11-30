"""Create and rebuild bundles."""

import json
import sys
from importlib.resources import files
from pathlib import Path

from . import archive, chunker, codec, manifest, secret, thread


def pack(source: Path, destination: Path, *, limit: int = 25000, max_posts: int = 30,
         dry_run: bool = False, method: str = "gzip", stdout: bool = False,
         password: str | None = None) -> None:
    if max_posts < 1:
        raise ValueError("maximum post count must be positive")
    is_directory = source.is_dir()
    data = archive.archive_directory(source) if is_directory else source.read_bytes()
    name = source.resolve().name if is_directory else source.name
    metadata = manifest.build(name, data, 1, method, kind="dir" if is_directory else "file")
    compressed = codec.compress(data, method)
    if password is not None:
        payload, salt, nonce = secret.encrypt(compressed, password, secret.associated_data(metadata))
        metadata.update(secret.metadata(salt, nonce))
        metadata["sha256"] = codec.sha256(payload)
    else:
        payload = compressed
    encoded = codec.encode_bytes(payload)
    identifier = metadata["sha256"][:12]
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
    metadata["chunks"] = chunks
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
    scrypt_library = templates.joinpath("scrypt.js").read_text(encoding="utf-8")
    scrypt_license = templates.joinpath("scrypt-LICENSE.txt").read_text(encoding="utf-8")
    html = html.replace("/* SCRYPT_LICENSE */", scrypt_license.replace("*/", "* /"))
    html = html.replace("/* SCRYPT_SOURCE */", scrypt_library)
    (destination / "decoder.html").write_text(html, encoding="utf-8")
    if stdout:
        sys.stdout.write(formatted)


def decode_payload(encoded: str, metadata: dict, password: str | None) -> tuple[bytes, bytes | None]:
    payload = codec.decode_bytes(encoded)
    if metadata.get("encrypted", False):
        if password is None:
            raise ValueError("encrypted bundle requires --password")
        salt, nonce = secret.parameters(metadata)
        compressed = secret.decrypt(payload, password, salt, nonce, secret.associated_data(metadata))
        digest_data = payload
    else:
        if password is not None:
            raise ValueError("bundle is not encrypted")
        compressed, digest_data = payload, None
    return codec.decompress(compressed, metadata["codec"]), digest_data


def unpack(posts_path: Path, output: Path, *, password: str | None = None) -> None:
    metadata = manifest.parse((posts_path.parent / "manifest.json").read_text(encoding="utf-8"))
    identifier, encoded, total = chunker.join(posts_path.read_text(encoding="utf-8"))
    data, digest_data = decode_payload(encoded, metadata, password)
    manifest.verify(metadata, identifier, total, data, digest_data=digest_data)
    output.write_bytes(data)
