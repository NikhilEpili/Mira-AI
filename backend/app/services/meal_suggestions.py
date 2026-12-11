"""Deprecated entrypoint — use nutrition_plan.nutrition_plan_for_profile."""

from app.models.fitness import FitnessProfile
from app.schemas.client import NutritionPlanResponse
from app.services.nutrition_plan import nutrition_plan_for_profile


def meal_suggestions_for_profile(profile: FitnessProfile | None, limit: int = 4) -> NutritionPlanResponse:
    _ = limit
    if profile is None:
        raise ValueError("Profile required")
    return nutrition_plan_for_profile(profile)