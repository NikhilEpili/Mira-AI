"""Training environment and equipment normalization for workout planning."""

GYM_ASSUMED_EQUIPMENT: list[str] = [
    "barbell",
    "dumbbells",
    "cable machine",
    "machines",
    "bench",
    "rack",
    "pull-up bar",
    "kettlebell",
    "treadmill",
    "rowing machine",
    "bike",
    "bodyweight",
]


def normalize_equipment(training_environment: str, equipment_available: list[str] | None) -> list[str]:
    env = (training_environment or "gym").lower()
    if env == "gym":
        return list(GYM_ASSUMED_EQUIPMENT)

    raw = [e.strip().lower() for e in (equipment_available or []) if e and str(e).strip()]
    merged = list(dict.fromkeys([*raw, "bodyweight"]))
    return merged


def equipment_label_for_display(training_environment: str, equipment_available: list[str] | None) -> str:
    env = (training_environment or "gym").lower()
    if env == "gym":
        return "Full gym access (all standard equipment assumed)"
    items = [e for e in (equipment_available or []) if e and str(e).strip()]
    return ", ".join(items) if items else "Bodyweight only"