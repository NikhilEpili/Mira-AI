from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class ExerciseItem(BaseModel):
    name: str
    sets: int
    reps: str
    rest_sec: int
    notes: str | None = None


class WorkoutSessionResponse(BaseModel):
    id: int
    scheduled_on: date | None = None
    day_label: str
    exercises: list[dict[str, Any]]
    status: str
    completed_at: datetime | None
    skipped_at: datetime | None
    skip_reason: str | None
    schedule_adjustment_note: str | None
    notes: str | None

    model_config = {"from_attributes": True}


class WorkoutPlanResponse(BaseModel):
    id: int
    title: str
    description: str | None
    focus: str
    duration_weeks: int
    schedule: dict[str, Any]
    is_active: bool
    is_published: bool = False
    published_at: datetime | None = None
    sessions: list[WorkoutSessionResponse] = []

    model_config = {"from_attributes": True}


class CompleteSessionRequest(BaseModel):
    notes: str | None = None


class SkipSessionRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


class UpdateSessionExercisesRequest(BaseModel):
    exercises: list[dict[str, Any]]