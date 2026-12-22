"""Persist and hydrate coach messages with AES-256-GCM encryption."""

from __future__ import annotations

from app.config import settings
from app.models.fitness import CoachMessage
from app.schemas.coach import CoachMessageResponse
from app.services.message_crypto import (
    ChatCryptoError,
    decrypt_payload,
    encrypt_plaintext,
    is_encrypted_blob,
)


def encrypt_for_storage(user_id: int, plaintext: str) -> str:
    return encrypt_plaintext(plaintext, user_id, settings.resolved_chat_encryption_key)


def decrypt_from_storage(user_id: int, stored: str) -> str:
    if not stored:
        return stored
    if not is_encrypted_blob(stored):
        # Legacy plaintext rows written before at-rest encryption.
        return stored
    return decrypt_payload(stored, user_id, settings.resolved_chat_encryption_key, purpose="storage")


def to_response(message: CoachMessage, user_id: int) -> CoachMessageResponse:
    try:
        content = decrypt_from_storage(user_id, message.content)
    except ChatCryptoError:
        content = "[Unable to decrypt message]"
    return CoachMessageResponse(
        id=message.id,
        role=message.role,
        content=content,
        created_at=message.created_at,
    )


def new_encrypted_message(user_id: int, role: str, plaintext: str) -> CoachMessage:
    return CoachMessage(
        user_id=user_id,
        role=role,
        content=encrypt_for_storage(user_id, plaintext),
    )


def history_for_llm(messages: list[CoachMessage], user_id: int) -> list[dict[str, str]]:
    history: list[dict[str, str]] = []
    for msg in messages:
        try:
            content = decrypt_from_storage(user_id, msg.content)
        except ChatCryptoError:
            continue
        history.append({"role": msg.role, "content": content})
    return history
