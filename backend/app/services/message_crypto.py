"""AES-256-GCM helpers for per-user chat message encryption at rest."""

from __future__ import annotations

import base64
import os
from functools import lru_cache

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

ENCRYPTION_PREFIX = "mira:v1:"
NONCE_BYTES = 12
KEY_BYTES = 32
HKDF_SALT = b"mira-chat-hkdf-v1"


class ChatCryptoError(ValueError):
    pass


@lru_cache(maxsize=1)
def _master_key_material(master_key_b64: str) -> bytes:
    raw = base64.urlsafe_b64decode(master_key_b64 + "=" * (-len(master_key_b64) % 4))
    if len(raw) != KEY_BYTES:
        raise ChatCryptoError("CHAT_ENCRYPTION_KEY must decode to 32 bytes")
    return raw


def derive_user_key(user_id: int, master_key_b64: str, *, purpose: str) -> bytes:
    material = _master_key_material(master_key_b64)
    info = f"mira-chat:{purpose}:{user_id}".encode()
    return HKDF(
        algorithm=hashes.SHA256(),
        length=KEY_BYTES,
        salt=HKDF_SALT,
        info=info,
    ).derive(material)


def _aad(user_id: int) -> bytes:
    return f"mira-user:{user_id}".encode()


def encrypt_plaintext(plaintext: str, user_id: int, master_key_b64: str, *, purpose: str = "storage") -> str:
    if not plaintext:
        return plaintext
    key = derive_user_key(user_id, master_key_b64, purpose=purpose)
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), _aad(user_id))
    blob = base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")
    return f"{ENCRYPTION_PREFIX}{blob}"


def decrypt_payload(stored: str, user_id: int, master_key_b64: str, *, purpose: str = "storage") -> str:
    if not stored:
        return stored
    if not is_encrypted_blob(stored):
        raise ChatCryptoError("payload is not encrypted")
    blob_b64 = stored[len(ENCRYPTION_PREFIX) :]
    try:
        raw = base64.urlsafe_b64decode(blob_b64 + "=" * (-len(blob_b64) % 4))
    except Exception as exc:
        raise ChatCryptoError("invalid ciphertext encoding") from exc
    if len(raw) < NONCE_BYTES + 16:
        raise ChatCryptoError("ciphertext too short")
    nonce, ciphertext = raw[:NONCE_BYTES], raw[NONCE_BYTES:]
    key = derive_user_key(user_id, master_key_b64, purpose=purpose)
    try:
        plain = AESGCM(key).decrypt(nonce, ciphertext, _aad(user_id))
    except Exception as exc:
        raise ChatCryptoError("decryption failed") from exc
    return plain.decode("utf-8")


def is_encrypted_blob(value: str | None) -> bool:
    return bool(value and value.startswith(ENCRYPTION_PREFIX))


def generate_master_key_b64() -> str:
    return base64.urlsafe_b64encode(os.urandom(KEY_BYTES)).decode("ascii").rstrip("=")
