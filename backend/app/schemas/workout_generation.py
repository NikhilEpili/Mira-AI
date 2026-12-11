from typing import Any, Literal

from pydantic import BaseModel, Field


GoalType = Literal[
    "general_fitness",
    "weight_loss",
    "muscle_gain",
    "endurance",
    "strength",
    "hyrox",
]

SplitType = Literal[
    "auto",
    "full_body",
    "upper_lower",
    "ppl",
    "ppl_upper_lower",
    "hyrox",
    "custom",
]


class ScheduleDay(BaseModel):
    day: str
    label: str | None = None
    muscles: list[str] = Field(default_factory=list)
    focus_tags: list[str] = Field(default_factory=list)


class WorkoutGenerationConfig(BaseModel):
    goal: GoalType = "general_fitness"
    split_type: SplitType = "auto"
    days_per_week: int = Field(default=3, ge=1, le=7)
    schedule: list[ScheduleDay] = Field(default_factory=list)
    environment: str = "gym"
    equipment: list[str] = Field(default_factory=list)
    fitness_level: str = "beginner"
    session_duration_min: int = Field(default=60, ge=20, le=120)
    client_name: str | None = None

    model_config = {"extra": "ignore"}


class SessionExerciseOut(BaseModel):
    name: str
    sets: int
    reps: str
    rest_sec: int
    exercise_id: int | None = None
    primary_muscles: list[str] = Field(default_factory=list)
    equipment_tokens: list[str] = Field(default_factory=list)


class GenerationResult(BaseModel):
    title: str
    description: str
    focus: str
    schedule: dict[str, Any]
    sessions: list[tuple[str, list[dict[str, Any]]]]
    warnings: list[str] = Field(default_factory=list)
    generation_config: dict[str, Any] = Field(default_factory=dict)


class SubstituteExerciseRequest(BaseModel):
    exercise_name: str
    session_muscles: list[str] = Field(default_factory=list)


class SubstituteExerciseResponse(BaseModel):
    original: str
    substitute: SessionExerciseOut
    warnings: list[str] = Field(default_factory=list)


class PreviewWorkoutRequest(BaseModel):
    trainer_request: str | None = None
    generation_config: WorkoutGenerationConfig | None = None
    primary_goal: str | None = None
    fitness_level: str | None = None
    weekly_workout_days: int | None = Field(default=None, ge=1, le=7)
    training_environment: str | None = None
    equipment_available: list[str] | None = None


class PreviewWorkoutResponse(BaseModel):
    title: str
    focus: str
    warnings: list[str]
    generation_config: dict[str, Any]
    sessions: list[dict[str, Any]]