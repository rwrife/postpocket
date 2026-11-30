"""Encode and decode the bytes carried by posts."""

import base64
import binascii
import gzip
import hashlib
import re
import zlib


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(gzip.compress(data, mtime=0)).decode("ascii").rstrip("=")


def decode(text: str) -> bytes:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        raise ValueError("invalid base64url data")
    try:
        compressed = base64.b64decode(text + "=" * (-len(text) % 4), altchars=b"-_", validate=True)
        return gzip.decompress(compressed)
    except (binascii.Error, ValueError, EOFError, OSError, zlib.error) as exc:
        raise ValueError("invalid base64url or gzip data") from exc
