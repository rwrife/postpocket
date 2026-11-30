"""Authenticated encryption for private bundles."""

import hashlib
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

N, R, P = 32768, 8, 1
MAXMEM = 128 * 1024 * 1024


def key(password: str, salt: bytes) -> bytes:
    if not password:
        raise ValueError("password must not be empty")
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P,
                          dklen=32, maxmem=MAXMEM)


def encrypt(data: bytes, password: str, associated_data: bytes) -> tuple[bytes, bytes, bytes]:
    salt, nonce = os.urandom(16), os.urandom(12)
    ciphertext = AESGCM(key(password, salt)).encrypt(nonce, data, associated_data)
    return ciphertext, salt, nonce


def decrypt(data: bytes, password: str, salt: bytes, nonce: bytes, associated_data: bytes) -> bytes:
    try:
        return AESGCM(key(password, salt)).decrypt(nonce, data, associated_data)
    except InvalidTag as exc:
        raise ValueError("incorrect password or corrupted encrypted bundle") from exc
