"""Encode and decode the bytes carried by posts."""

import base64
import binascii
import gzip
import hashlib
import lzma
import re
import zlib


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode(data: bytes, method: str = "gzip") -> str:
    if method == "gzip":
        compressed = gzip.compress(data, mtime=0)
    elif method == "lzma":
        compressed = lzma.compress(data, format=lzma.FORMAT_ALONE)
    else:
        raise ValueError(f"unsupported codec: {method}")
    return base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")


def decode(text: str, method: str = "gzip") -> bytes:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        raise ValueError("invalid base64url data")
    try:
        compressed = base64.b64decode(text + "=" * (-len(text) % 4), altchars=b"-_", validate=True)
        if method == "gzip":
            return gzip.decompress(compressed)
        if method == "lzma":
            return lzma.decompress(compressed, format=lzma.FORMAT_ALONE)
        raise ValueError(f"unsupported codec: {method}")
    except (binascii.Error, ValueError, EOFError, OSError, zlib.error, lzma.LZMAError) as exc:
        raise ValueError(f"invalid base64url or {method} data") from exc
