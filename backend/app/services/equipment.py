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
    "sled",
    "ski_erg",
    "wall_ball",
    "sandbag",
    "box",
    "battle_ropes",
    "resistance_bands",
]


def normalize_equipment(training_environment: str, equipment_available: list[str] | None) -> list[str]:
    env = (training_environment or "gym").lower()
    if env == "gym":
        return list(GYM_ASSUMED_EQUIPMENT)

    raw = [e.strip().lower() for e in (equipment_available or []) if e and str(e).strip()]
    merged = list(dict.fromkeys([*raw, "bodyweight"]))
    return merged


def equipment_tokens_satisfied(required: list[str], available: set[str]) -> bool:
    """Every required token must be satisfied; bodyweight is always allowed."""
    if not required:
        return True
    for token in required:
        low = token.lower()
        if low == "bodyweight":
            continue
        if not _token_available(low, available):
            return False
    return True


def _token_available(token: str, available: set[str]) -> bool:
    for item in available:
        low = item.lower()
        if token == low or token in low or low in token:
            return True
    return False


def equipment_label_for_display(training_environment: str, equipment_available: list[str] | None) -> str:
    env = (training_environment or "gym").lower()
    if env == "gym":
        return "Full gym access (all standard equipment assumed)"
    items = [e for e in (equipment_available or []) if e and str(e).strip()]
    return ", ".join(items) if items else "Bodyweight only"