from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.deps import get_client_user
from app.models.fitness import FitnessProfile, WorkoutModificationRequest
from app.models.user import User
from app.routers.progress import dashboard_stats
from app.schemas.client import (
    ClientDashboardResponse,
    LlmConsentResponse,
    MealSuggestionsResponse,
    ModificationRequestCreate,
    ModificationRequestCreated,
)
from app.schemas.workout import WorkoutPlanResponse, WorkoutSessionResponse
from app.services.nutrition_plan import nutrition_plan_for_profile
from app.services.workout_helpers import get_active_plan, next_pending_session

router = APIRouter(prefix="/client", tags=["client"])


@router.get("/dashboard", response_model=ClientDashboardResponse)
async def client_dashboard(
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> ClientDashboardResponse:
    stats = await dashboard_stats(user, db)
    profile_result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == user.id))
    profile = profile_result.scalar_one_or_none()
    plan = await get_active_plan(db, user.id)
    today = next_pending_session(plan)
    if plan is None:
        welcome = (
            f"Hey {user.display_name} — I'm MIRA. Your profile is saved for your trainer. "
            "Once they share your plan, workouts will appear by date here and in Workouts."
        )
    else:
        welcome = (
            f"Hey {user.display_name} — I'm MIRA. "
            + (
                f"Today's focus: {today.day_label}. Let's move with intention."
                if today
                else "You're caught up on assigned sessions. Recovery or a light walk works too."
            )
        )
    return ClientDashboardResponse(
        welcome_message=welcome,
        stats=stats,
        profile=profile,
        today_session=WorkoutSessionResponse.model_validate(today) if today else None,
        active_plan=WorkoutPlanResponse.model_validate(plan) if plan else None,
    )


@router.get("/workout/today", response_model=WorkoutSessionResponse | None)
async def today_workout(
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> WorkoutSessionResponse | None:
    plan = await get_active_plan(db, user.id)
    session = next_pending_session(plan)
    return WorkoutSessionResponse.model_validate(session) if session else None


@router.get("/meals/suggestions", response_model=MealSuggestionsResponse)
async def meals(
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> MealSuggestionsResponse:
    profile_result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == user.id))
    profile = profile_result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Complete your profile first")
    return nutrition_plan_for_profile(profile)


@router.post("/llm-consent", response_model=LlmConsentResponse)
async def accept_llm_consent(
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> LlmConsentResponse:
    if user.llm_data_consent_at is None:
        user.llm_data_consent_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(user)
    return LlmConsentResponse(llm_data_consent_at=user.llm_data_consent_at)


@router.post("/modification-requests", response_model=ModificationRequestCreated, status_code=201)
async def create_modification_request(
    body: ModificationRequestCreate,
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> ModificationRequestCreated:
    if body.request_type == "permanent" and user.trainer_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No trainer assigned")
    mod = WorkoutModificationRequest(
        client_id=user.id,
        trainer_id=user.trainer_id,
        session_id=body.session_id,
        request_type=body.request_type,
        description=body.description,
        status="pending",
    )
    db.add(mod)
    await db.commit()
    await db.refresh(mod)
    return ModificationRequestCreated(id=mod.id)