"""Create and validate bundle metadata."""

import json

from .codec import sha256


def build(name: str, data: bytes, chunks: int, method: str = "gzip", *, kind: str = "file") -> dict:
    result = {"version": 1, "name": name, "size": len(data), "chunks": chunks,
              "sha256": sha256(data), "codec": method, "type": kind}
    if kind == "dir":
        result["archive"] = "tar"
    return result


def parse(text: str) -> dict:
    try:
        manifest = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("invalid manifest JSON") from exc
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be an object")
    if (type(manifest.get("version")) is not int or manifest["version"] != 1
            or manifest.get("codec") not in ("gzip", "lzma")):
        raise ValueError("unsupported manifest version or codec")
    kind, archive_format = manifest.get("type", "file"), manifest.get("archive")
    if not ((kind == "file" and archive_format is None) or (kind == "dir" and archive_format == "tar")):
        raise ValueError("invalid manifest type or archive format")
    if (not isinstance(manifest.get("name"), str) or not manifest["name"]
            or type(manifest.get("size")) is not int or manifest["size"] < 0
            or type(manifest.get("chunks")) is not int or manifest["chunks"] < 1
            or not isinstance(manifest.get("sha256"), str)
            or len(manifest["sha256"]) != 64
            or any(c not in "0123456789abcdef" for c in manifest["sha256"])):
        raise ValueError("invalid manifest fields")
    return manifest


def verify(manifest: dict, identifier: str, total: int, data: bytes) -> None:
    digest = sha256(data)
    if (manifest["chunks"] != total or manifest["size"] != len(data)
            or manifest["sha256"] != digest or identifier != digest[:12]):
        raise ValueError("manifest integrity check failed")
