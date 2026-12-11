from app.services.mira_chat import (
    INTENT_GENERAL,
    INTENT_SESSION_TWEAK,
    INTENT_WORKOUT_CHANGE,
    classify_intent,
)


def test_leg_day_add_is_session_tweak_not_trainer_request():
    assert classify_intent("I want to add Leg Press on Saturday (Leg day).") == INTENT_SESSION_TWEAK


def test_adjust_session_is_session_tweak():
    assert classify_intent("Adjust the leg day workout accordingly") == INTENT_SESSION_TWEAK


def test_program_change_still_notifies_trainer_intent():
    assert classify_intent("Please change my program to 5 days Push Pull Legs") == INTENT_WORKOUT_CHANGE


def test_explicit_trainer_review_is_workout_change():
    assert classify_intent("Notify trainer I need a different leg day every week") == INTENT_WORKOUT_CHANGE


def test_general_question_stays_general():
    assert classify_intent("How long should I rest between heavy sets?") == INTENT_GENERAL