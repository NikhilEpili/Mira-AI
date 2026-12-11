from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class SetPerformed(BaseModel):
    reps: int | None = Field(default=None, ge=0, le=200)
    weight_kg: float | None = Field(default=None, ge=0, le=500)
    completed: bool = True


class ExerciseLogItem(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    prescription_sets: int | None = None
    prescription_reps: str | None = None
    prescription_rest_sec: int | None = None
    sets_performed: list[SetPerformed] = Field(default_factory=list)


class RoutineProgressUpsert(BaseModel):
    session_id: int
    performed_on: date
    exercises: list[ExerciseLogItem] = Field(min_length=1)
    client_notes: str | None = Field(default=None, max_length=4000)
    mark_session_complete: bool = True
    expected_revision: int | None = None
    idempotency_key: str | None = Field(default=None, max_length=64)


class RoutineProgressUpdate(BaseModel):
    performed_on: date | None = None
    exercises: list[ExerciseLogItem] = Field(min_length=1)
    client_notes: str | None = Field(default=None, max_length=4000)
    mark_session_complete: bool = True
    expected_revision: int


class RoutineProgressResponse(BaseModel):
    id: int
    session_id: int
    plan_id: int
    performed_on: date
    day_label: str
    scheduled_on: date | None
    session_status: str
    exercises: list[dict[str, Any]]
    client_notes: str | None
    anomaly_flags: list[str]
    revision: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}