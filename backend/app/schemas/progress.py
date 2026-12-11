from datetime import date

from pydantic import BaseModel, Field


class ProgressEntryCreate(BaseModel):
    recorded_on: date
    weight_kg: float | None = Field(default=None, ge=20, le=300)
    body_fat_pct: float | None = Field(default=None, ge=3, le=60)
    workouts_completed: int = Field(default=0, ge=0, le=14)
    notes: str | None = None


class ProgressEntryResponse(ProgressEntryCreate):
    id: int

    model_config = {"from_attributes": True}


class DashboardStats(BaseModel):
    active_plan_title: str | None
    workouts_completed_this_week: int
    coach_messages_count: int
    latest_weight_kg: float | None
    streak_days: int