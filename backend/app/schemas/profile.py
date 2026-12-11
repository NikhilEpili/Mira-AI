from typing import Any

from pydantic import BaseModel, Field


class FitnessProfileUpsert(BaseModel):
    age: int | None = Field(default=None, ge=13, le=100)
    height_cm: float | None = Field(default=None, ge=100, le=250)
    weight_kg: float | None = Field(default=None, ge=30, le=300)
    fitness_level: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    primary_goal: str = Field(
        default="general_fitness",
        pattern="^(general_fitness|weight_loss|muscle_gain|endurance|strength)$",
    )
    weekly_workout_days: int = Field(default=3, ge=1, le=7)
    training_environment: str = Field(
        default="gym",
        pattern="^(gym|home|bodyweight|calisthenics)$",
    )
    equipment_available: list[str] = Field(default_factory=list)
    diet_type: str = Field(
        default="non_vegetarian",
        pattern="^(vegetarian|vegan|eggetarian|non_vegetarian)$",
    )
    allergies: str | None = None
    food_exclusions: str | None = None
    injuries_notes: str | None = None


class FitnessProfileResponse(FitnessProfileUpsert):
    id: int
    user_id: int
    equipment_available: list[Any]

    model_config = {"from_attributes": True}