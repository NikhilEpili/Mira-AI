from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field

from app.schemas.profile import FitnessProfileResponse
from app.schemas.workout import WorkoutPlanResponse


class TrainerDashboardStats(BaseModel):
    total_clients: int
    active_clients: int
    workouts_completed_this_week: int
    pending_modification_requests: int


class ClientSummary(BaseModel):
    id: int
    public_id: str
    email: EmailStr
    display_name: str
    primary_goal: str | None
    fitness_level: str | None
    workouts_completed: int
    workouts_skipped: int
    pending_sessions: int

    model_config = {"from_attributes": True}


class CreateClientRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(default="Mira123!", min_length=8, max_length=128)


class AssignWorkoutRequest(BaseModel):
    title: str | None = None
    primary_goal: str | None = None
    fitness_level: str | None = None
    weekly_workout_days: int | None = Field(default=None, ge=1, le=7)
    training_environment: str | None = None
    trainer_notes: str | None = None
    use_mira: bool = True


class ClientDetailResponse(BaseModel):
    id: int
    public_id: str
    email: EmailStr
    display_name: str
    profile: FitnessProfileResponse | None
    active_plan: WorkoutPlanResponse | None
    draft_plan: WorkoutPlanResponse | None


class ModificationRequestResponse(BaseModel):
    id: int
    client_id: int
    client_name: str
    session_id: int | None
    request_type: str
    description: str
    proposed_changes: dict[str, Any] | None
    status: str
    trainer_response: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ResolveModificationRequest(BaseModel):
    trainer_response: str | None = None