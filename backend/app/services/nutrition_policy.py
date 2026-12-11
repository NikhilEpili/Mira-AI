"""Nutrition guardrails for Mira — India-first meal ideas."""

INDIAN_NUTRITION_POLICY = """Nutrition (India-first): suggest familiar Indian home-style meals (dal, rice, roti, sabzi, khichdi, idli, dosa, poha, paratha, regional curries). Never suggest beef or pork. For non-vegetarian clients use poultry, fish, or eggs only. Avoid Western-only, fusion, or exotic dishes unless the user explicitly asks. Respect vegetarian, vegan, eggetarian, and non-vegetarian preferences, allergies, and exclusions; meal ideas only — no unsupported medical claims."""

_BANNED_MEAL_TERMS = ("beef", "pork", "bacon", "ham", "salami", "prosciutto", "steak", "burger")


def meal_text_allowed(text: str) -> bool:
    lower = text.lower()
    return not any(term in lower for term in _BANNED_MEAL_TERMS)