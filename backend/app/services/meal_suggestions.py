from app.models.fitness import FitnessProfile
from app.schemas.client import MealSuggestionsResponse
from app.services.nutrition_policy import meal_text_allowed

DISCLAIMER = (
    "Indian-style meal ideas only — not medical or personalized nutrition advice. "
    "No beef or pork. Consult a registered dietitian for clinical needs."
)

_MEALS: dict[str, list[str]] = {
    "vegetarian": [
        "Rajma chawal with kachumber salad",
        "Paneer bhurji with roti and mixed sabzi",
        "Moong dal chilla with mint chutney",
        "Vegetable khichdi with curd (or plant yogurt if vegan)",
    ],
    "vegan": [
        "Masoor dal with jeera rice and aloo gobi",
        "Chana masala with roti",
        "Vegetable poha with peas, peanuts, and lemon",
        "Idli with sambar and coconut chutney",
    ],
    "eggetarian": [
        "Anda bhurji with multigrain roti",
        "Dal khichdi with boiled eggs",
        "Egg curry with rice and cucumber raita",
        "Vegetable besan chilla with anda bhurji on the side",
    ],
    "non_vegetarian": [
        "Tandoori chicken with roti and green salad",
        "Fish curry (rohu or similar) with rice and beans sabzi",
        "Chicken stir-fry with vegetables and millets",
        "Egg bhurji with paratha and sautéed vegetables",
    ],
}


def meal_suggestions_for_profile(profile: FitnessProfile | None, limit: int = 4) -> MealSuggestionsResponse:
    diet = profile.diet_type if profile else "non_vegetarian"
    base = list(_MEALS.get(diet, _MEALS["non_vegetarian"]))
    if profile and profile.food_exclusions:
        exclusions = profile.food_exclusions.lower()
        base = [m for m in base if not any(ex in m.lower() for ex in exclusions.split(","))]
    if profile and profile.allergies:
        allergens = profile.allergies.lower()
        base = [m for m in base if not any(a in m.lower() for a in allergens.split(","))]
    base = [m for m in base if meal_text_allowed(m)]
    goal_note = ""
    if profile:
        if profile.primary_goal == "weight_loss":
            goal_note = " Favor lean protein and high-fiber portions aligned with a modest calorie deficit."
        elif profile.primary_goal == "muscle_gain":
            goal_note = " Include a protein source each meal; add complex carbs around training."
    suggestions = base[:limit]
    if goal_note and suggestions:
        suggestions[0] = suggestions[0] + goal_note
    return MealSuggestionsResponse(diet_type=diet, suggestions=suggestions, disclaimer=DISCLAIMER)