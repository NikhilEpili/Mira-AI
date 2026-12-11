from app.services.equipment import equipment_tokens_satisfied
from app.services.workout_engine.generator import config_from_profile, generate_workout_plan
from app.services.workout_engine.parsing import parse_trainer_request_rules


class _Profile:
    primary_goal = "muscle_gain"
    fitness_level = "intermediate"
    weekly_workout_days = 4
    training_environment = "gym"
    equipment_available: list[str] = []


def test_equipment_is_strict_not_implicit_any():
    available = {"dumbbells", "bodyweight"}
    assert equipment_tokens_satisfied(["barbell", "rack"], available) is False
    assert equipment_tokens_satisfied(["dumbbells", "bench"], available) is False
    assert equipment_tokens_satisfied(["dumbbells"], available) is True


def test_custom_weekday_schedule_parses_three_sessions():
    notes = (
        "Monday chest and shoulders, Wednesday back, biceps and triceps, Saturday legs."
    )
    cfg = parse_trainer_request_rules(notes, _Profile())
    assert cfg is not None
    assert cfg.split_type == "custom"
    assert len(cfg.schedule) == 3
    result = generate_workout_plan(cfg)
    assert len(result.sessions) == 3
    assert all(len(exercises) >= 2 for _, exercises in result.sessions)


def test_home_equipment_filters_barbell_lifts():
    cfg = config_from_profile(
        "muscle_gain",
        "beginner",
        3,
        training_environment="home",
        equipment_available=["resistance_bands", "yoga_mat"],
    )
    result = generate_workout_plan(cfg)
    names = {ex["name"].lower() for _, sess in result.sessions for ex in sess}
    assert not any("barbell" in name for name in names)