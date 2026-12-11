"""Nutrition guardrails for Mira — India-first meal ideas."""

INDIAN_NUTRITION_POLICY = """Nutrition (training-focused, India-first): structure advice around macros, meal timing around workouts, hydration, and micronutrients (iron, calcium, B12 for plant-based diets). Use familiar home-style Indian foods. For non-vegetarian clients prioritize poultry, fish, and eggs with vegetarian sides. Vegetarian and vegan clients stay plant-based. Do not mention prohibited meats by name. Respect allergies and exclusions; no medical claims."""

_BANNED_MEAL_TERMS = ("beef", "pork", "bacon", "ham", "salami", "prosciutto", "steak", "burger")


def meal_text_allowed(text: str) -> bool:
    lower = text.lower()
    return not any(term in lower for term in _BANNED_MEAL_TERMS)