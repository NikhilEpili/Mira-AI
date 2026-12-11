from typing import Any

from app.services.equipment import normalize_equipment

GOAL_FOCUS: dict[str, str] = {
    "general_fitness": "balanced",
    "weight_loss": "metabolic",
    "muscle_gain": "hypertrophy",
    "endurance": "cardio",
    "strength": "strength",
}

_EXERCISE_LIBRARY: dict[str, list[dict[str, Any]]] = {
    "balanced": [
        {"name": "Bodyweight Squat", "sets": 3, "reps": "12-15", "rest_sec": 60, "equipment_any": ["bodyweight"]},
        {"name": "Push-Up", "sets": 3, "reps": "8-12", "rest_sec": 60, "equipment_any": ["bodyweight"]},
        {"name": "Dumbbell Row", "sets": 3, "reps": "10-12", "rest_sec": 60, "equipment_any": ["dumbbells"]},
        {"name": "Plank", "sets": 3, "reps": "30-45s", "rest_sec": 45, "equipment_any": ["bodyweight"]},
        {"name": "Glute Bridge", "sets": 3, "reps": "12-15", "rest_sec": 45, "equipment_any": ["bodyweight"]},
    ],
    "metabolic": [
        {"name": "Jumping Jacks", "sets": 3, "reps": "45s", "rest_sec": 30, "equipment_any": ["bodyweight"]},
        {"name": "Goblet Squat", "sets": 4, "reps": "12", "rest_sec": 45, "equipment_any": ["dumbbells", "kettlebell"]},
        {"name": "Mountain Climbers", "sets": 3, "reps": "40s", "rest_sec": 30, "equipment_any": ["bodyweight"]},
        {"name": "Kettlebell Swing", "sets": 4, "reps": "15", "rest_sec": 45, "equipment_any": ["kettlebell", "dumbbells"]},
        {"name": "Burpees", "sets": 3, "reps": "10", "rest_sec": 45, "equipment_any": ["bodyweight"]},
    ],
    "hypertrophy": [
        {"name": "Barbell Back Squat", "sets": 4, "reps": "8-10", "rest_sec": 90, "equipment_any": ["barbell", "rack"]},
        {"name": "Bench Press", "sets": 4, "reps": "8-10", "rest_sec": 90, "equipment_any": ["barbell", "bench"]},
        {"name": "Romanian Deadlift", "sets": 3, "reps": "10", "rest_sec": 90, "equipment_any": ["barbell", "dumbbells"]},
        {"name": "Lat Pulldown", "sets": 3, "reps": "10-12", "rest_sec": 75, "equipment_any": ["cable machine"]},
        {"name": "Dumbbell Shoulder Press", "sets": 3, "reps": "10-12", "rest_sec": 75, "equipment_any": ["dumbbells"]},
    ],
    "cardio": [
        {
            "name": "Treadmill Intervals",
            "sets": 6,
            "reps": "1 min hard / 1 min easy",
            "rest_sec": 0,
            "equipment_any": ["treadmill"],
        },
        {"name": "Cycling", "sets": 1, "reps": "20 min steady", "rest_sec": 0, "equipment_any": ["bike", "machines"]},
        {"name": "Rowing", "sets": 5, "reps": "500m", "rest_sec": 90, "equipment_any": ["rowing machine"]},
        {"name": "Jump Rope", "sets": 5, "reps": "60s", "rest_sec": 30, "equipment_any": ["bodyweight"]},
    ],
    "strength": [
        {"name": "Deadlift", "sets": 5, "reps": "5", "rest_sec": 180, "equipment_any": ["barbell"]},
        {"name": "Overhead Press", "sets": 4, "reps": "5", "rest_sec": 120, "equipment_any": ["barbell", "dumbbells"]},
        {"name": "Front Squat", "sets": 4, "reps": "6", "rest_sec": 120, "equipment_any": ["barbell", "rack"]},
        {"name": "Weighted Pull-Up", "sets": 4, "reps": "5", "rest_sec": 120, "equipment_any": ["pull-up bar"]},
        {"name": "Barbell Row", "sets": 4, "reps": "6", "rest_sec": 120, "equipment_any": ["barbell"]},
    ],
}

DAY_LABELS = ["Monday", "Wednesday", "Friday", "Saturday", "Tuesday", "Thursday", "Sunday"]

_BEGINNER_EXERCISES_PER_SESSION = 3
_DEFAULT_EXERCISES_PER_SESSION = 4


def _token_matches_equipment(token: str, available: set[str]) -> bool:
    token = token.lower()
    if token == "bodyweight":
        return True
    for item in available:
        low = item.lower()
        if token in low or low in token:
            return True
    return False


def _exercise_usable(exercise: dict[str, Any], available: set[str], *, gym_access: bool) -> bool:
    if gym_access:
        return True
    options: list[str] = exercise.get("equipment_any") or ["bodyweight"]
    return any(_token_matches_equipment(opt, available) for opt in options)


def _filter_exercises_for_profile(
    exercises: list[dict[str, Any]],
    training_environment: str,
    equipment_available: list[str] | None,
) -> list[dict[str, Any]]:
    gym_access = (training_environment or "gym").lower() == "gym"
    available = set(normalize_equipment(training_environment, equipment_available))
    filtered = [ex for ex in exercises if _exercise_usable(ex, available, gym_access=gym_access)]
    if filtered:
        return filtered
    # Fallback: bodyweight-only so home users without gear still get a plan
    bodyweight = [ex for ex in exercises if "bodyweight" in (ex.get("equipment_any") or [])]
    return bodyweight or exercises[:_BEGINNER_EXERCISES_PER_SESSION]


def _session_exercise_count(fitness_level: str, pool_size: int) -> int:
    if fitness_level == "beginner":
        return min(_BEGINNER_EXERCISES_PER_SESSION, pool_size)
    return min(_DEFAULT_EXERCISES_PER_SESSION, pool_size)


def _pick_session_exercises(pool: list[dict[str, Any]], session_index: int, count: int) -> list[dict[str, Any]]:
    if not pool or count <= 0:
        return []
    stride = max(1, len(pool) // max(count, 1))
    start = (session_index * stride) % len(pool)
    picked: list[dict[str, Any]] = []
    for j in range(count):
        ex = pool[(start + j) % len(pool)]
        if not picked or picked[-1]["name"] != ex["name"]:
            picked.append(dict(ex))
    while len(picked) < count and len(pool) > len(picked):
        for ex in pool:
            if ex["name"] not in {p["name"] for p in picked}:
                picked.append(dict(ex))
                if len(picked) >= count:
                    break
    return picked


def build_plan_payload(
    primary_goal: str,
    fitness_level: str,
    weekly_workout_days: int,
    *,
    training_environment: str = "gym",
    equipment_available: list[str] | None = None,
) -> tuple[str, str, str, dict[str, Any], list[tuple[str, list[dict[str, Any]]]]]:
    focus = GOAL_FOCUS.get(primary_goal, "balanced")
    library = _EXERCISE_LIBRARY[focus]
    pool = _filter_exercises_for_profile(library, training_environment, equipment_available)
    days = min(max(weekly_workout_days, 1), 7)
    env_label = "gym" if (training_environment or "gym").lower() == "gym" else "home"
    title = f"MIRA {focus.replace('_', ' ').title()} — {days} days/week ({env_label})"
    description = (
        f"Personalized plan for {fitness_level} level, optimized for {primary_goal.replace('_', ' ')}."
    )
    schedule = {
        "days_per_week": days,
        "fitness_level": fitness_level,
        "primary_goal": primary_goal,
        "training_environment": training_environment,
    }
    per_session = _session_exercise_count(fitness_level, len(pool))
    sessions: list[tuple[str, list[dict[str, Any]]]] = []
    for i in range(days):
        day = DAY_LABELS[i % len(DAY_LABELS)]
        variant = _pick_session_exercises(pool, i, per_session)
        sessions.append((f"{day} — Session {i + 1}", variant))
    return title, description, focus, schedule, sessions