"""Authenticated encryption for private bundles."""

import hashlib
import json
import os

from . import codec

N, R, P = 32768, 8, 1
MAXMEM = 128 * 1024 * 1024


def associated_data(metadata: dict) -> bytes:
    fields = [metadata["version"], metadata["codec"], metadata["name"], metadata["size"],
              metadata.get("type", "file"), metadata.get("archive")]
    return json.dumps(fields, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def metadata(salt: bytes, nonce: bytes) -> dict:
    return {"encrypted": True, "kdf": {"name": "scrypt", "n": N, "r": R, "p": P,
                                      "salt": codec.encode_bytes(salt)},
            "nonce": codec.encode_bytes(nonce)}


def parameters(metadata: dict) -> tuple[bytes, bytes]:
    kdf = metadata.get("kdf")
    if (not isinstance(kdf, dict) or kdf.get("name") != "scrypt"
            or type(kdf.get("n")) is not int or kdf["n"] != N
            or type(kdf.get("r")) is not int or kdf["r"] != R
            or type(kdf.get("p")) is not int or kdf["p"] != P
            or not isinstance(kdf.get("salt"), str) or not isinstance(metadata.get("nonce"), str)):
        raise ValueError("invalid or unsupported encryption parameters")
    try:
        salt, nonce = codec.decode_bytes(kdf["salt"]), codec.decode_bytes(metadata["nonce"])
    except ValueError as exc:
        raise ValueError("invalid encryption salt or nonce") from exc
    if len(salt) != 16 or len(nonce) != 12:
        raise ValueError("invalid encryption salt or nonce length")
    return salt, nonce


def _crypto():
    try:
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ModuleNotFoundError as exc:
        if exc.name != "cryptography":
            raise
        raise ValueError("encryption requires the optional dependency: install postpocket[encryption]") from exc
    return AESGCM, InvalidTag


def key(password: str, salt: bytes) -> bytes:
    if not password:
        raise ValueError("password must not be empty")
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P,
                          dklen=32, maxmem=MAXMEM)


def encrypt(data: bytes, password: str, associated_data: bytes) -> tuple[bytes, bytes, bytes]:
    aesgcm, _ = _crypto()
    salt, nonce = os.urandom(16), os.urandom(12)
    ciphertext = aesgcm(key(password, salt)).encrypt(nonce, data, associated_data)
    return ciphertext, salt, nonce


def decrypt(data: bytes, password: str, salt: bytes, nonce: bytes, associated_data: bytes) -> bytes:
    aesgcm, invalid_tag = _crypto()
    try:
        return aesgcm(key(password, salt)).decrypt(nonce, data, associated_data)
    except invalid_tag as exc:
        raise ValueError("incorrect password or corrupted encrypted bundle") from exc
