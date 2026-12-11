from typing import Any

GOAL_FOCUS: dict[str, str] = {
    "general_fitness": "balanced",
    "weight_loss": "metabolic",
    "muscle_gain": "hypertrophy",
    "endurance": "cardio",
    "strength": "strength",
}

_EXERCISE_LIBRARY: dict[str, list[dict[str, Any]]] = {
    "balanced": [
        {"name": "Bodyweight Squat", "sets": 3, "reps": "12-15", "rest_sec": 60},
        {"name": "Push-Up", "sets": 3, "reps": "8-12", "rest_sec": 60},
        {"name": "Dumbbell Row", "sets": 3, "reps": "10-12", "rest_sec": 60},
        {"name": "Plank", "sets": 3, "reps": "30-45s", "rest_sec": 45},
    ],
    "metabolic": [
        {"name": "Jumping Jacks", "sets": 3, "reps": "45s", "rest_sec": 30},
        {"name": "Goblet Squat", "sets": 4, "reps": "12", "rest_sec": 45},
        {"name": "Mountain Climbers", "sets": 3, "reps": "40s", "rest_sec": 30},
        {"name": "Kettlebell Swing", "sets": 4, "reps": "15", "rest_sec": 45},
    ],
    "hypertrophy": [
        {"name": "Barbell Back Squat", "sets": 4, "reps": "8-10", "rest_sec": 90},
        {"name": "Bench Press", "sets": 4, "reps": "8-10", "rest_sec": 90},
        {"name": "Romanian Deadlift", "sets": 3, "reps": "10", "rest_sec": 90},
        {"name": "Lat Pulldown", "sets": 3, "reps": "10-12", "rest_sec": 75},
    ],
    "cardio": [
        {"name": "Treadmill Intervals", "sets": 6, "reps": "1 min hard / 1 min easy", "rest_sec": 0},
        {"name": "Cycling", "sets": 1, "reps": "20 min steady", "rest_sec": 0},
        {"name": "Rowing", "sets": 5, "reps": "500m", "rest_sec": 90},
    ],
    "strength": [
        {"name": "Deadlift", "sets": 5, "reps": "5", "rest_sec": 180},
        {"name": "Overhead Press", "sets": 4, "reps": "5", "rest_sec": 120},
        {"name": "Front Squat", "sets": 4, "reps": "6", "rest_sec": 120},
        {"name": "Weighted Pull-Up", "sets": 4, "reps": "5", "rest_sec": 120},
    ],
}

DAY_LABELS = ["Monday", "Wednesday", "Friday", "Saturday", "Tuesday", "Thursday", "Sunday"]


def build_plan_payload(
    primary_goal: str,
    fitness_level: str,
    weekly_workout_days: int,
) -> tuple[str, str, str, dict[str, Any], list[tuple[str, list[dict[str, Any]]]]]:
    focus = GOAL_FOCUS.get(primary_goal, "balanced")
    exercises = _EXERCISE_LIBRARY[focus]
    days = min(max(weekly_workout_days, 1), 7)
    title = f"MIRA {focus.replace('_', ' ').title()} — {days} days/week"
    description = (
        f"Personalized plan for {fitness_level} level, optimized for {primary_goal.replace('_', ' ')}."
    )
    schedule = {
        "days_per_week": days,
        "fitness_level": fitness_level,
        "primary_goal": primary_goal,
    }
    sessions: list[tuple[str, list[dict[str, Any]]]] = []
    for i in range(days):
        day = DAY_LABELS[i % len(DAY_LABELS)]
        variant = exercises if fitness_level != "beginner" else exercises[:3]
        sessions.append((f"{day} — Session {i + 1}", list(variant)))
    return title, description, focus, schedule, sessions