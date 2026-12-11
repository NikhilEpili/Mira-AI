from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models.fitness import CoachMessage, ProgressEntry, WorkoutPlan, WorkoutSession
from app.models.user import User
from app.schemas.progress import DashboardStats, ProgressEntryCreate, ProgressEntryResponse

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("", response_model=list[ProgressEntryResponse])
async def list_progress(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ProgressEntry]:
    result = await db.execute(
        select(ProgressEntry)
        .where(ProgressEntry.user_id == user.id)
        .order_by(ProgressEntry.recorded_on.desc())
        .limit(90)
    )
    return list(result.scalars().all())


@router.post("", response_model=ProgressEntryResponse, status_code=201)
async def add_progress(
    body: ProgressEntryCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProgressEntry:
    entry = ProgressEntry(user_id=user.id, **body.model_dump())
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return entry


@router.get("/dashboard", response_model=DashboardStats)
async def dashboard_stats(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardStats:
    plan_result = await db.execute(
        select(WorkoutPlan).where(WorkoutPlan.user_id == user.id, WorkoutPlan.is_active.is_(True))
    )
    plan = plan_result.scalar_one_or_none()

    week_start = date.today() - timedelta(days=date.today().weekday())
    if plan:
        completed_result = await db.execute(
            select(func.count(WorkoutSession.id)).where(
                WorkoutSession.plan_id == plan.id,
                WorkoutSession.status == "completed",
                func.date(WorkoutSession.completed_at) >= week_start,
            )
        )
        workouts_week = int(completed_result.scalar() or 0)
    else:
        workouts_week = 0

    msg_count_result = await db.execute(
        select(func.count(CoachMessage.id)).where(CoachMessage.user_id == user.id)
    )
    coach_count = int(msg_count_result.scalar() or 0)

    weight_result = await db.execute(
        select(ProgressEntry.weight_kg)
        .where(ProgressEntry.user_id == user.id, ProgressEntry.weight_kg.isnot(None))
        .order_by(ProgressEntry.recorded_on.desc())
        .limit(1)
    )
    latest_weight = weight_result.scalar_one_or_none()

    streak = 0
    cursor = date.today()
    while True:
        day_result = await db.execute(
            select(ProgressEntry.id).where(
                ProgressEntry.user_id == user.id,
                ProgressEntry.recorded_on == cursor,
                ProgressEntry.workouts_completed > 0,
            )
        )
        if day_result.scalar_one_or_none() is None:
            break
        streak += 1
        cursor -= timedelta(days=1)

    return DashboardStats(
        active_plan_title=plan.title if plan else None,
        workouts_completed_this_week=workouts_week,
        coach_messages_count=coach_count,
        latest_weight_kg=float(latest_weight) if latest_weight is not None else None,
        streak_days=streak,
    )