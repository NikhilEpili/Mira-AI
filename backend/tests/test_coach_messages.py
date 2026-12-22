from datetime import UTC, datetime

from app.models.fitness import CoachMessage
from app.services.coach_messages import decrypt_from_storage, encrypt_for_storage, history_for_llm, to_response


def test_coach_message_encrypts_at_rest():
    plain = "Add leg press on Saturday"
    stored = encrypt_for_storage(user_id=99, plaintext=plain)
    assert stored != plain
    assert decrypt_from_storage(99, stored) == plain


def test_history_for_llm_skips_corrupt_rows():
    good = CoachMessage(
        id=1,
        user_id=5,
        role="user",
        content=encrypt_for_storage(5, "hello"),
        created_at=datetime.now(UTC),
    )
    bad = CoachMessage(
        id=2,
        user_id=5,
        role="assistant",
        content="mira:v1:invalid",
        created_at=datetime.now(UTC),
    )
    history = history_for_llm([good, bad], user_id=5)
    assert history == [{"role": "user", "content": "hello"}]


def test_to_response_decrypts_content():
    msg = CoachMessage(
        id=3,
        user_id=8,
        role="assistant",
        content=encrypt_for_storage(8, "Stay consistent"),
        created_at=datetime.now(UTC),
    )
    response = to_response(msg, user_id=8)
    assert response.content == "Stay consistent"