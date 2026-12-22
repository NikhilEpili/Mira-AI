from datetime import datetime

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


class MacroTargets(BaseModel):
    calories_kcal: int
    protein_g: int
    carbs_g: int
    fat_g: int
    fiber_g: int


class MicronutrientNote(BaseModel):
    name: str
    amount: str
    note: str


class MealSlot(BaseModel):
    name: str
    foods: str
    purpose: str


class NutritionDayPlan(BaseModel):
    day_label: str
    training_note: str
    meals: list[MealSlot]
    macros: MacroTargets
    micronutrients: list[MicronutrientNote]


class NutritionPlanResponse(BaseModel):
    diet_type: str
    primary_goal: str
    goal_summary: str
    daily_targets: MacroTargets
    days: list[NutritionDayPlan]
    disclaimer: str


class MealSuggestionsResponse(NutritionPlanResponse):
    """Backward-compatible alias for the nutrition API."""


class LlmConsentResponse(BaseModel):
    llm_data_consent_at: datetime