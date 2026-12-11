from pydantic import BaseModel, Field

from app.schemas.progress import DashboardStats
from app.schemas.profile import FitnessProfileResponse
from app.schemas.workout import WorkoutPlanResponse, WorkoutSessionResponse


class ClientDashboardResponse(BaseModel):
    welcome_message: str
    stats: DashboardStats
    profile: FitnessProfileResponse | None
    today_session: WorkoutSessionResponse | None
    active_plan: WorkoutPlanResponse | None


class ModificationRequestCreate(BaseModel):
    request_type: str = Field(pattern="^(permanent|temporary)$")
    description: str = Field(min_length=1, max_length=2000)
    session_id: int | None = None


class ModificationRequestCreated(BaseModel):
    id: int
    detail: str = "Request submitted"


class MealSuggestionsResponse(BaseModel):
    diet_type: str
    suggestions: list[str]
    disclaimer: str