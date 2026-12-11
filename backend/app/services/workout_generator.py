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
        {"name": "Walking Lunge", "sets": 3, "reps": "10/leg", "rest_sec": 60, "equipment_any": ["bodyweight", "dumbbells"]},
        {"name": "Dumbbell Shoulder Press", "sets": 3, "reps": "10-12", "rest_sec": 60, "equipment_any": ["dumbbells"]},
    ],
    "metabolic": [
        {"name": "Jumping Jacks", "sets": 3, "reps": "45s", "rest_sec": 30, "equipment_any": ["bodyweight"]},
        {"name": "Goblet Squat", "sets": 4, "reps": "12", "rest_sec": 45, "equipment_any": ["dumbbells", "kettlebell"]},
        {"name": "Mountain Climbers", "sets": 3, "reps": "40s", "rest_sec": 30, "equipment_any": ["bodyweight"]},
        {"name": "Kettlebell Swing", "sets": 4, "reps": "15", "rest_sec": 45, "equipment_any": ["kettlebell", "dumbbells"]},
        {"name": "Burpees", "sets": 3, "reps": "10", "rest_sec": 45, "equipment_any": ["bodyweight"]},
        {"name": "Battle Rope Waves", "sets": 4, "reps": "30s", "rest_sec": 30, "equipment_any": ["bodyweight"]},
        {"name": "Box Step-Ups", "sets": 3, "reps": "12/leg", "rest_sec": 45, "equipment_any": ["bodyweight", "bench"]},
    ],
    "hypertrophy": [
        {"name": "Barbell Back Squat", "sets": 4, "reps": "8-10", "rest_sec": 90, "equipment_any": ["barbell", "rack"]},
        {"name": "Bench Press", "sets": 4, "reps": "8-10", "rest_sec": 90, "equipment_any": ["barbell", "bench"]},
        {"name": "Romanian Deadlift", "sets": 3, "reps": "10", "rest_sec": 90, "equipment_any": ["barbell", "dumbbells"]},
        {"name": "Lat Pulldown", "sets": 3, "reps": "10-12", "rest_sec": 75, "equipment_any": ["cable machine"]},
        {"name": "Dumbbell Shoulder Press", "sets": 3, "reps": "10-12", "rest_sec": 75, "equipment_any": ["dumbbells"]},
        {"name": "Barbell Row", "sets": 4, "reps": "8-10", "rest_sec": 90, "equipment_any": ["barbell"]},
        {"name": "Incline Dumbbell Press", "sets": 3, "reps": "10-12", "rest_sec": 75, "equipment_any": ["dumbbells", "bench"]},
        {"name": "Leg Press", "sets": 3, "reps": "12-15", "rest_sec": 75, "equipment_any": ["machines"]},
        {"name": "Walking Lunge", "sets": 3, "reps": "10/leg", "rest_sec": 60, "equipment_any": ["dumbbells", "bodyweight"]},
        {"name": "Cable Triceps Pushdown", "sets": 3, "reps": "12-15", "rest_sec": 60, "equipment_any": ["cable machine"]},
        {"name": "Face Pull", "sets": 3, "reps": "15-20", "rest_sec": 60, "equipment_any": ["cable machine"]},
        {"name": "Dumbbell Curl", "sets": 3, "reps": "10-12", "rest_sec": 60, "equipment_any": ["dumbbells"]},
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
        {"name": "Elliptical", "sets": 1, "reps": "25 min moderate", "rest_sec": 0, "equipment_any": ["machines"]},
        {"name": "Stair Climber", "sets": 1, "reps": "15 min steady", "rest_sec": 0, "equipment_any": ["machines"]},
    ],
    "strength": [
        {"name": "Deadlift", "sets": 5, "reps": "5", "rest_sec": 180, "equipment_any": ["barbell"]},
        {"name": "Overhead Press", "sets": 4, "reps": "5", "rest_sec": 120, "equipment_any": ["barbell", "dumbbells"]},
        {"name": "Front Squat", "sets": 4, "reps": "6", "rest_sec": 120, "equipment_any": ["barbell", "rack"]},
        {"name": "Weighted Pull-Up", "sets": 4, "reps": "5", "rest_sec": 120, "equipment_any": ["pull-up bar"]},
        {"name": "Barbell Row", "sets": 4, "reps": "6", "rest_sec": 120, "equipment_any": ["barbell"]},
        {"name": "Bench Press", "sets": 5, "reps": "5", "rest_sec": 180, "equipment_any": ["barbell", "bench"]},
        {"name": "Barbell Back Squat", "sets": 5, "reps": "5", "rest_sec": 180, "equipment_any": ["barbell", "rack"]},
    ],
}

DAY_LABELS = ["Monday", "Wednesday", "Friday", "Saturday", "Tuesday", "Thursday", "Sunday"]

_BEGINNER_EXERCISES_PER_SESSION = 3
_DEFAULT_EXERCISES_PER_SESSION = 4

# Per focus: days per week -> list of (session title suffix, exercise names in order).
# Sessions are designed so the same lift does not repeat on consecutive days.
_SPLIT_TEMPLATES: dict[str, dict[int, list[tuple[str, list[str]]]]] = {
    "hypertrophy": {
        1: [
            ("Full Body", [
                "Barbell Back Squat",
                "Bench Press",
                "Barbell Row",
                "Romanian Deadlift",
            ]),
        ],
        2: [
            ("Upper", ["Bench Press", "Barbell Row", "Dumbbell Shoulder Press", "Lat Pulldown"]),
            ("Lower", ["Barbell Back Squat", "Romanian Deadlift", "Leg Press", "Walking Lunge"]),
        ],
        3: [
            ("Push", ["Bench Press", "Incline Dumbbell Press", "Dumbbell Shoulder Press", "Cable Triceps Pushdown"]),
            ("Pull", ["Barbell Row", "Lat Pulldown", "Face Pull", "Dumbbell Curl"]),
            ("Legs", ["Barbell Back Squat", "Romanian Deadlift", "Leg Press", "Walking Lunge"]),
        ],
        4: [
            ("Upper A", ["Bench Press", "Barbell Row", "Dumbbell Shoulder Press", "Cable Triceps Pushdown"]),
            ("Lower A", ["Barbell Back Squat", "Romanian Deadlift", "Leg Press", "Walking Lunge"]),
            ("Upper B", ["Incline Dumbbell Press", "Lat Pulldown", "Face Pull", "Dumbbell Curl"]),
            ("Lower B", ["Barbell Back Squat", "Leg Press", "Walking Lunge", "Romanian Deadlift"]),
        ],
        5: [
            ("Push", ["Bench Press", "Incline Dumbbell Press", "Dumbbell Shoulder Press", "Cable Triceps Pushdown"]),
            ("Pull", ["Barbell Row", "Lat Pulldown", "Face Pull", "Dumbbell Curl"]),
            ("Legs", ["Barbell Back Squat", "Romanian Deadlift", "Leg Press", "Walking Lunge"]),
            ("Upper", ["Incline Dumbbell Press", "Barbell Row", "Lat Pulldown", "Dumbbell Shoulder Press"]),
            ("Lower", ["Leg Press", "Walking Lunge", "Romanian Deadlift", "Barbell Back Squat"]),
        ],
    },
    "strength": {
        1: [("Full Body", ["Barbell Back Squat", "Bench Press", "Deadlift", "Overhead Press"])],
        2: [
            ("Squat + Press", ["Barbell Back Squat", "Overhead Press", "Front Squat"]),
            ("Hinge + Pull", ["Deadlift", "Barbell Row", "Weighted Pull-Up"]),
        ],
        3: [
            ("Squat", ["Barbell Back Squat", "Front Squat", "Romanian Deadlift"]),
            ("Press", ["Bench Press", "Overhead Press", "Barbell Row"]),
            ("Pull", ["Deadlift", "Weighted Pull-Up", "Barbell Row"]),
        ],
        4: [
            ("Lower A", ["Barbell Back Squat", "Front Squat"]),
            ("Upper A", ["Bench Press", "Barbell Row"]),
            ("Lower B", ["Deadlift", "Romanian Deadlift"]),
            ("Upper B", ["Overhead Press", "Weighted Pull-Up"]),
        ],
    },
    "balanced": {
        1: [("Full Body", ["Bodyweight Squat", "Push-Up", "Dumbbell Row", "Plank"])],
        2: [
            ("Full Body A", ["Bodyweight Squat", "Push-Up", "Dumbbell Row", "Plank"]),
            ("Full Body B", ["Walking Lunge", "Glute Bridge", "Dumbbell Shoulder Press", "Push-Up"]),
        ],
        3: [
            ("Full Body A", ["Bodyweight Squat", "Push-Up", "Dumbbell Row"]),
            ("Full Body B", ["Walking Lunge", "Dumbbell Shoulder Press", "Plank"]),
            ("Full Body C", ["Glute Bridge", "Push-Up", "Dumbbell Row"]),
        ],
        4: [
            ("Full Body A", ["Bodyweight Squat", "Push-Up", "Dumbbell Row", "Plank"]),
            ("Full Body B", ["Walking Lunge", "Dumbbell Shoulder Press", "Glute Bridge"]),
            ("Full Body C", ["Bodyweight Squat", "Dumbbell Row", "Push-Up"]),
            ("Full Body D", ["Walking Lunge", "Plank", "Glute Bridge"]),
        ],
    },
    "metabolic": {
        1: [("Circuit", ["Goblet Squat", "Mountain Climbers", "Kettlebell Swing", "Burpees"])],
        2: [
            ("Circuit A", ["Jumping Jacks", "Goblet Squat", "Burpees", "Mountain Climbers"]),
            ("Circuit B", ["Kettlebell Swing", "Box Step-Ups", "Battle Rope Waves", "Jumping Jacks"]),
        ],
        3: [
            ("Circuit A", ["Goblet Squat", "Mountain Climbers", "Kettlebell Swing"]),
            ("Circuit B", ["Burpees", "Box Step-Ups", "Jumping Jacks"]),
            ("Circuit C", ["Battle Rope Waves", "Goblet Squat", "Kettlebell Swing"]),
        ],
    },
    "cardio": {
        1: [("Cardio", ["Cycling"])],
        2: [
            ("Intervals", ["Treadmill Intervals", "Rowing"]),
            ("Steady State", ["Cycling", "Elliptical"]),
        ],
        3: [
            ("Intervals", ["Treadmill Intervals"]),
            ("Endurance", ["Cycling"]),
            ("Mixed", ["Rowing", "Jump Rope"]),
        ],
        4: [
            ("Run", ["Treadmill Intervals"]),
            ("Bike", ["Cycling"]),
            ("Row", ["Rowing"]),
            ("Conditioning", ["Jump Rope", "Stair Climber"]),
        ],
    },
}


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
    bodyweight = [ex for ex in exercises if "bodyweight" in (ex.get("equipment_any") or [])]
    return bodyweight or exercises[:_BEGINNER_EXERCISES_PER_SESSION]


def _session_exercise_count(fitness_level: str, template_len: int) -> int:
    if fitness_level == "beginner":
        return min(_BEGINNER_EXERCISES_PER_SESSION, template_len)
    return min(_DEFAULT_EXERCISES_PER_SESSION, template_len)


def _index_by_name(pool: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {ex["name"]: ex for ex in pool}


def _materialize_session(
    names: list[str],
    pool: list[dict[str, Any]],
    max_count: int,
) -> list[dict[str, Any]]:
    by_name = _index_by_name(pool)
    picked: list[dict[str, Any]] = []
    used: set[str] = set()
    for name in names:
        if len(picked) >= max_count:
            break
        ex = by_name.get(name)
        if ex is None or name in used:
            continue
        picked.append(dict(ex))
        used.add(name)
    if len(picked) < max_count:
        for ex in pool:
            if len(picked) >= max_count:
                break
            if ex["name"] not in used:
                picked.append(dict(ex))
                used.add(ex["name"])
    return picked


def _split_for_days(focus: str, days: int) -> list[tuple[str, list[str]]]:
    focus_splits = _SPLIT_TEMPLATES.get(focus, {})
    if days in focus_splits:
        return focus_splits[days]
    if focus_splits:
        nearest = min(focus_splits.keys(), key=lambda d: abs(d - days))
        base = focus_splits[nearest]
        if days <= len(base):
            return base[:days]
        extra: list[tuple[str, list[str]]] = []
        for i in range(days - len(base)):
            src = base[i % len(base)]
            extra.append((f"{src[0]} (variant {i + 2})", list(src[1])))
        return [*base, *extra]
    return []


def _disjoint_fallback_sessions(
    pool: list[dict[str, Any]],
    days: int,
    per_session: int,
) -> list[tuple[str, list[dict[str, Any]]]]:
    """Last resort: partition the pool so sessions share as few lifts as possible."""
    sessions: list[tuple[str, list[dict[str, Any]]]] = []
    offset = 0
    for i in range(days):
        day = DAY_LABELS[i % len(DAY_LABELS)]
        chunk: list[dict[str, Any]] = []
        attempts = 0
        while len(chunk) < per_session and attempts < len(pool) * 2:
            ex = dict(pool[offset % len(pool)])
            if not any(c["name"] == ex["name"] for c in chunk):
                chunk.append(ex)
            offset += 1
            attempts += 1
        sessions.append((f"{day} — Session {i + 1}", chunk))
    return sessions


def _build_sessions(
    focus: str,
    pool: list[dict[str, Any]],
    days: int,
    fitness_level: str,
) -> list[tuple[str, list[dict[str, Any]]]]:
    templates = _split_for_days(focus, days)
    if not templates:
        per_session = _session_exercise_count(fitness_level, len(pool))
        return _disjoint_fallback_sessions(pool, days, per_session)

    sessions: list[tuple[str, list[dict[str, Any]]]] = []
    for i, (suffix, names) in enumerate(templates[:days]):
        day = DAY_LABELS[i % len(DAY_LABELS)]
        count = _session_exercise_count(fitness_level, len(names))
        exercises = _materialize_session(names, pool, count)
        sessions.append((f"{day} — {suffix}", exercises))
    return sessions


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
    sessions = _build_sessions(focus, pool, days, fitness_level)
    return title, description, focus, schedule, sessions