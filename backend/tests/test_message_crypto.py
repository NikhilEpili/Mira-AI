import pytest

from app.services.message_crypto import (
    ChatCryptoError,
    decrypt_payload,
    encrypt_plaintext,
    generate_master_key_b64,
    is_encrypted_blob,
)


def test_round_trip_storage_encryption():
    master = generate_master_key_b64()
    plain = "Leg day + high-protein lunch ideas"
    stored = encrypt_plaintext(plain, user_id=42, master_key_b64=master, purpose="storage")
    assert is_encrypted_blob(stored)
    restored = decrypt_payload(stored, user_id=42, master_key_b64=master, purpose="storage")
    assert restored == plain


def test_wrong_user_cannot_decrypt():
    master = generate_master_key_b64()
    stored = encrypt_plaintext("secret", user_id=1, master_key_b64=master)
    with pytest.raises(ChatCryptoError):
        decrypt_payload(stored, user_id=2, master_key_b64=master)


def test_plaintext_payload_is_rejected():
    master = generate_master_key_b64()
    with pytest.raises(ChatCryptoError):
        decrypt_payload("not-encrypted", user_id=1, master_key_b64=master)


def test_tampered_ciphertext_fails():
    master = generate_master_key_b64()
    stored = encrypt_plaintext("secret", user_id=1, master_key_b64=master)
    tampered = stored[:-2] + "aa"
    with pytest.raises(ChatCryptoError):
        decrypt_payload(tampered, user_id=1, master_key_b64=master)
