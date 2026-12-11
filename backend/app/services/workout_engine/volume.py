from __future__ import annotations

from typing import Any

from app.schemas.workout_generation import WorkoutGenerationConfig
from app.services.workout_engine.constants import (
    MAX_EXERCISES_PER_SESSION,
    MAX_SETS_PER_MUSCLE_WEEKLY,
    MIN_EXERCISES_PER_SESSION,
)

_GOAL_SETS_REPS: dict[str, dict[str, tuple[int, str, int]]] = {
    "muscle_gain": {
        "compound": (4, "8-10", 90),
        "isolation": (3, "10-12", 60),
        "cardio": (1, "15-20 min", 0),
    },
    "weight_loss": {
        "compound": (3, "12-15", 45),
        "isolation": (3, "12-15", 45),
        "cardio": (1, "20-30 min", 0),
    },
    "general_fitness": {
        "compound": (3, "10-12", 75),
        "isolation": (3, "12-15", 60),
        "cardio": (1, "15-20 min", 0),
    },
    "strength": {
        "compound": (5, "3-5", 180),
        "isolation": (3, "8-10", 90),
        "cardio": (1, "10-15 min", 0),
    },
    "endurance": {
        "compound": (3, "15-20", 45),
        "isolation": (2, "15-20", 45),
        "cardio": (1, "25-40 min", 0),
    },
    "hyrox": {
        "compound": (4, "12-15", 60),
        "isolation": (3, "12-15", 45),
        "cardio": (4, "400-800m or 60s", 90),
    },
}


def prescribe_sets_reps(
    config: WorkoutGenerationConfig,
    exercise: dict[str, Any],
) -> tuple[int, str, int]:
    goal_table = _GOAL_SETS_REPS.get(config.goal, _GOAL_SETS_REPS["general_fitness"])
    category = (exercise.get("category") or "strength").lower()
    if category == "cardio" or "conditioning" in (exercise.get("tags") or []):
        key = "cardio"
    else:
        key = "compound" if (exercise.get("mechanics") or "compound") == "compound" else "isolation"

    sets, reps, rest = goal_table[key]
    if config.fitness_level == "beginner":
        sets = max(2, sets - 1)
        rest = max(45, rest - 15)
    elif config.fitness_level == "advanced" and key == "compound" and config.goal == "strength":
        sets = min(6, sets + 1)
    return sets, reps, rest


def max_exercises_for_session(config: WorkoutGenerationConfig) -> int:
    duration = config.session_duration_min
    if duration <= 35:
        cap = 4
    elif duration <= 50:
        cap = 6
    else:
        cap = MAX_EXERCISES_PER_SESSION
    if config.fitness_level == "beginner":
        cap = min(cap, 5)
    return cap


def validate_plan(
    config: WorkoutGenerationConfig,
    sessions: list[tuple[str, list[dict[str, Any]]]],
) -> list[str]:
    warnings: list[str] = []
    muscle_weekly_sets: dict[str, int] = {}
    prev_muscles: set[str] = set()

    for _label, exercises in sessions:
        session_muscles: set[str] = set()
        for ex in exercises:
            for muscle in ex.get("primary_muscles") or []:
                session_muscles.add(muscle)
                muscle_weekly_sets[muscle] = muscle_weekly_sets.get(muscle, 0) + int(ex.get("sets") or 0)

        if len(exercises) < MIN_EXERCISES_PER_SESSION:
            warnings.append(
                f"Session '{_label}' has only {len(exercises)} exercise(s); "
                f"target is at least {MIN_EXERCISES_PER_SESSION}."
            )

        overlap = session_muscles & prev_muscles
        if overlap and config.goal in ("muscle_gain", "strength"):
            warnings.append(
                f"Recovery note: muscles {sorted(overlap)} repeat on consecutive training days."
            )
        prev_muscles = session_muscles

    for muscle, weekly_sets in muscle_weekly_sets.items():
        if weekly_sets > MAX_SETS_PER_MUSCLE_WEEKLY:
            warnings.append(
                f"Volume high for '{muscle}': {weekly_sets} weekly sets (guideline ≤ {MAX_SETS_PER_MUSCLE_WEEKLY})."
            )

    if config.goal == "hyrox" and config.days_per_week < 3:
        warnings.append("HYROX programs typically need at least 3 training days per week.")

    return warnings