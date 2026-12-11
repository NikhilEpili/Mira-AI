from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.deps import get_client_user
from app.models.fitness import WorkoutPlan, WorkoutSession
from app.models.user import User
from app.schemas.workout import CompleteSessionRequest, SkipSessionRequest, WorkoutPlanResponse
from app.services.trainer_notify import REQUEST_MISSED, REQUEST_SCHEDULE, notify_trainer
from app.services.workout_helpers import skip_session

SKIP_ADJUSTMENT_NOTE = (
    "Session rescheduled logically — we are not doubling volume on your next workout."
)

router = APIRouter(prefix="/workouts", tags=["workouts"])


@router.get("/active", response_model=WorkoutPlanResponse | None)
async def get_active_plan(
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> WorkoutPlan | None:
    result = await db.execute(
        select(WorkoutPlan)
        .where(
            WorkoutPlan.user_id == user.id,
            WorkoutPlan.is_active.is_(True),
            WorkoutPlan.is_published.is_(True),
        )
        .options(selectinload(WorkoutPlan.sessions))
    )
    return result.scalar_one_or_none()


@router.post("/regenerate", response_model=WorkoutPlanResponse)
async def regenerate_plan(
    _: User = Depends(get_client_user),
) -> WorkoutPlan:
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Workout plans are created by your trainer. Ask them to assign or update your program.",
    )


@router.post("/sessions/{session_id}/complete", response_model=WorkoutPlanResponse)
async def complete_session(
    session_id: int,
    body: CompleteSessionRequest,
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> WorkoutPlan:
    result = await db.execute(
        select(WorkoutSession)
        .join(WorkoutPlan)
        .where(WorkoutSession.id == session_id, WorkoutPlan.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    session.status = "completed"
    session.completed_at = datetime.now(UTC)
    session.notes = body.notes
    await db.commit()

    plan_result = await db.execute(
        select(WorkoutPlan)
        .where(WorkoutPlan.id == session.plan_id)
        .options(selectinload(WorkoutPlan.sessions))
    )
    return plan_result.scalar_one()


@router.post("/sessions/{session_id}/skip", response_model=WorkoutPlanResponse)
async def skip_workout_session(
    session_id: int,
    body: SkipSessionRequest,
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> WorkoutPlan:
    result = await db.execute(
        select(WorkoutSession)
        .join(WorkoutPlan)
        .where(WorkoutSession.id == session_id, WorkoutPlan.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if session.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Session already resolved")
    await skip_session(db, session, body.reason, SKIP_ADJUSTMENT_NOTE)
    await notify_trainer(
        db,
        user,
        request_type=REQUEST_MISSED,
        description=f"Client skipped '{session.day_label}': {body.reason.strip()}",
        session_id=session.id,
        proposed_changes={
            "action_needed": "offer_schedule_adjustment",
            "note": "Do not double the next workout without trainer approval.",
        },
    )
    await notify_trainer(
        db,
        user,
        request_type=REQUEST_SCHEDULE,
        description=(
            f"Schedule adjustment requested after skip on '{session.day_label}'. "
            "Trainer should propose a reasonable reschedule."
        ),
        session_id=session.id,
    )
    await db.commit()

    plan_result = await db.execute(
        select(WorkoutPlan)
        .where(WorkoutPlan.id == session.plan_id)
        .options(selectinload(WorkoutPlan.sessions))
    )
    return plan_result.scalar_one()