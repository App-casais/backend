import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings


def _key():
    raw = os.environ.get("COMMENT_ENCRYPTION_KEY")
    if raw:
        try:
            key = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
        except ValueError as exc:
            raise ValueError("COMMENT_ENCRYPTION_KEY is invalid") from exc
        if len(key) not in (16, 24, 32):
            raise ValueError("COMMENT_ENCRYPTION_KEY must decode to an AES key")
        return key
    return hashlib.sha256(settings.SECRET_KEY.encode()).digest()


def encrypt(plaintext):
    nonce = os.urandom(12)
    return b"v1:" + nonce + AESGCM(_key()).encrypt(nonce, plaintext.encode(), None)


def decrypt(ciphertext):
    if not bytes(ciphertext).startswith(b"v1:"):
        raise ValueError("Unknown encrypted comment version")
    data = bytes(ciphertext)[3:]
    return AESGCM(_key()).decrypt(data[:12], data[12:], None).decode()
