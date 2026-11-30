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


def compress(data: bytes, method: str = "gzip") -> bytes:
    if method == "gzip":
        return gzip.compress(data, mtime=0)
    if method == "lzma":
        return lzma.compress(data, format=lzma.FORMAT_ALONE)
    raise ValueError(f"unsupported codec: {method}")


def encode_bytes(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def decode_bytes(text: str) -> bytes:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        raise ValueError("invalid base64url data")
    try:
        return base64.b64decode(text + "=" * (-len(text) % 4), altchars=b"-_", validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("invalid base64url data") from exc


def decompress(compressed: bytes, method: str = "gzip") -> bytes:
    try:
        if method == "gzip":
            return gzip.decompress(compressed)
        if method == "lzma":
            return lzma.decompress(compressed, format=lzma.FORMAT_ALONE)
        raise ValueError(f"unsupported codec: {method}")
    except (ValueError, EOFError, OSError, zlib.error, lzma.LZMAError) as exc:
        raise ValueError(f"invalid {method} data") from exc


def encode(data: bytes, method: str = "gzip") -> str:
    return encode_bytes(compress(data, method))


def decode(text: str, method: str = "gzip") -> bytes:
    return decompress(decode_bytes(text), method)
