from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.profile import FitnessProfileResponse
from app.schemas.workout import WorkoutPlanResponse
from app.security import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, PasswordPolicyError, validate_password


class TrainerDashboardStats(BaseModel):
    total_clients: int
    active_clients: int
    workouts_completed_this_week: int
    pending_modification_requests: int
    invite_code: str | None = None


class InviteCodeResponse(BaseModel):
    invite_code: str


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
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)

    @field_validator("password")
    @classmethod
    def password_policy(cls, value: str) -> str:
        try:
            return validate_password(value)
        except PasswordPolicyError as exc:
            raise ValueError(str(exc)) from exc


class AssignWorkoutRequest(BaseModel):
    title: str | None = None
    primary_goal: str | None = None
    fitness_level: str | None = None
    weekly_workout_days: int | None = Field(default=None, ge=1, le=7)
    training_environment: str | None = None
    trainer_notes: str | None = Field(default=None, max_length=4000)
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
    trainer_response: str | None = Field(default=None, max_length=2000)
