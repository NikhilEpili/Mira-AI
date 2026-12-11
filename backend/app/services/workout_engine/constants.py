DAY_LABELS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

WEEKDAY_INDEX = {name.lower(): i for i, name in enumerate(DAY_LABELS)}

GOAL_FOCUS: dict[str, str] = {
    "general_fitness": "balanced",
    "weight_loss": "metabolic",
    "muscle_gain": "hypertrophy",
    "endurance": "cardio",
    "strength": "strength",
    "hyrox": "hyrox",
}

MUSCLE_ALIASES: dict[str, list[str]] = {
    "chest": ["chest"],
    "shoulders": ["shoulders"],
    "back": ["lats", "middle-back", "lower-back", "traps"],
    "lats": ["lats"],
    "biceps": ["biceps"],
    "triceps": ["triceps"],
    "quadriceps": ["quadriceps"],
    "quads": ["quadriceps"],
    "hamstrings": ["hamstrings"],
    "glutes": ["glutes"],
    "calves": ["calves"],
    "legs": ["quadriceps", "hamstrings", "glutes", "calves"],
    "arms": ["biceps", "triceps"],
    "core": ["abdominals", "obliques"],
    "abdominals": ["abdominals"],
    "forearms": ["forearms"],
}

DIFFICULTY_RANK = {"beginner": 0, "intermediate": 1, "advanced": 2}

BEGINNER_EXERCISES_PER_MUSCLE = 1
DEFAULT_EXERCISES_PER_MUSCLE = 2
MAX_EXERCISES_PER_SESSION = 8
MIN_EXERCISES_PER_SESSION = 2

MAX_SETS_PER_MUSCLE_WEEKLY = 22
MAX_CONSECUTIVE_DAYS_SAME_MUSCLE = 1