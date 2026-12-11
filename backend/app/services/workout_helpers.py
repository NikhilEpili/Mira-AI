from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.fitness import WorkoutPlan, WorkoutSession

HOME_BODYWEIGHT_ALTERNATIVES: list[dict[str, Any]] = [
    {"name": "Bodyweight Squat", "sets": 3, "reps": "15", "rest_sec": 45},
    {"name": "Push-Up (incline if needed)", "sets": 3, "reps": "10-12", "rest_sec": 45},
    {"name": "Glute Bridge", "sets": 3, "reps": "15", "rest_sec": 45},
    {"name": "Plank", "sets": 3, "reps": "40s", "rest_sec": 30},
]

SHORT_SESSION_ALTERNATIVES: list[dict[str, Any]] = [
    {"name": "Goblet / Bodyweight Squat", "sets": 2, "reps": "12", "rest_sec": 40},
    {"name": "Push-Up", "sets": 2, "reps": "10", "rest_sec": 40},
    {"name": "Row (band or dumbbell)", "sets": 2, "reps": "12", "rest_sec": 40},
]


async def get_active_plan(db: AsyncSession, user_id: int, *, published_only: bool = True) -> WorkoutPlan | None:
    stmt = select(WorkoutPlan).where(WorkoutPlan.user_id == user_id, WorkoutPlan.is_active.is_(True))
    if published_only:
        stmt = stmt.where(WorkoutPlan.is_published.is_(True))
    result = await db.execute(stmt.options(selectinload(WorkoutPlan.sessions)))
    return result.scalar_one_or_none()


async def get_trainer_draft_plan(db: AsyncSession, user_id: int) -> WorkoutPlan | None:
    result = await db.execute(
        select(WorkoutPlan)
        .where(WorkoutPlan.user_id == user_id, WorkoutPlan.is_published.is_(False))
        .order_by(WorkoutPlan.created_at.desc())
        .limit(1)
        .options(selectinload(WorkoutPlan.sessions))
    )
    return result.scalar_one_or_none()


def next_pending_session(plan: WorkoutPlan | None) -> WorkoutSession | None:
    if plan is None:
        return None
    pending = [s for s in plan.sessions if s.status == "pending"]

    def sort_key(s: WorkoutSession) -> tuple:
        sched = s.scheduled_on.isoformat() if s.scheduled_on else "z"
        return (sched, s.id)

    pending.sort(key=sort_key)
    return pending[0] if pending else None


async def skip_session(
    db: AsyncSession,
    session: WorkoutSession,
    reason: str,
    adjustment_note: str,
) -> None:
    session.status = "skipped"
    session.skipped_at = datetime.now(UTC)
    session.skip_reason = reason.strip()
    session.schedule_adjustment_note = adjustment_note
    await db.flush()


def format_exercises(exercises: list[dict[str, Any]]) -> str:
    lines = []
    for ex in exercises:
        lines.append(f"- {ex['name']}: {ex['sets']}×{ex['reps']}")
    return "\n".join(lines)