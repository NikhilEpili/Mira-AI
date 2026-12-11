from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.fitness import WorkoutPlan, WorkoutSession
from app.models.user import User
from app.services.plan_scheduling import schedule_session_dates
from app.services.trainer_plan_mira import mira_trainer_plan_brief
from app.services.workout_generator import build_plan_payload
from app.models.fitness import FitnessProfile


async def delete_client_drafts(db: AsyncSession, client_id: int) -> None:
    drafts = await db.execute(
        select(WorkoutPlan.id).where(
            WorkoutPlan.user_id == client_id,
            WorkoutPlan.is_published.is_(False),
        )
    )
    draft_ids = [row[0] for row in drafts.all()]
    if draft_ids:
        await db.execute(delete(WorkoutSession).where(WorkoutSession.plan_id.in_(draft_ids)))
        await db.execute(delete(WorkoutPlan).where(WorkoutPlan.id.in_(draft_ids)))


async def create_draft_plan(
    db: AsyncSession,
    client: User,
    trainer: User,
    profile: FitnessProfile,
    *,
    title: str | None = None,
    trainer_notes: str = "",
    use_mira: bool = True,
) -> WorkoutPlan:
    await delete_client_drafts(db, client.id)
    if use_mira:
        plan_title, description, focus, schedule, sessions = await mira_trainer_plan_brief(
            db, trainer, client, profile, trainer_notes=trainer_notes
        )
    else:
        plan_title, description, focus, schedule, sessions = build_plan_payload(
            profile.primary_goal,
            profile.fitness_level,
            profile.weekly_workout_days,
        )
    if title:
        plan_title = title

    if profile.training_environment == "home":
        sessions = [(label, ex[:3]) for label, ex in sessions]

    plan = WorkoutPlan(
        user_id=client.id,
        assigned_by_trainer_id=trainer.id,
        title=plan_title,
        description=description,
        focus=focus,
        schedule=schedule,
        is_active=False,
        is_published=False,
    )
    db.add(plan)
    await db.flush()
    dates = schedule_session_dates([label for label, _ in sessions])
    for (day_label, exercises), scheduled_on in zip(sessions, dates, strict=False):
        db.add(
            WorkoutSession(
                plan_id=plan.id,
                day_label=day_label,
                scheduled_on=scheduled_on,
                exercises=exercises,
            )
        )
    await db.flush()
    return plan


async def publish_plan(db: AsyncSession, plan_id: int, client_id: int) -> WorkoutPlan:
    active_result = await db.execute(
        select(WorkoutPlan).where(WorkoutPlan.user_id == client_id, WorkoutPlan.is_published.is_(True))
    )
    for old in active_result.scalars().all():
        old.is_active = False

    result = await db.execute(
        select(WorkoutPlan)
        .where(WorkoutPlan.id == plan_id, WorkoutPlan.user_id == client_id)
        .options(selectinload(WorkoutPlan.sessions))
    )
    plan = result.scalar_one()
    if plan.is_published:
        raise ValueError("Plan already published")
    plan.is_published = True
    plan.is_active = True
    plan.published_at = datetime.now(UTC)
    if plan.sessions and plan.sessions[0].scheduled_on is None:
        dates = schedule_session_dates([s.day_label for s in plan.sessions])
        for session, scheduled_on in zip(plan.sessions, dates, strict=False):
            session.scheduled_on = scheduled_on
    await db.flush()
    return plan


async def update_draft_session_exercises(
    db: AsyncSession,
    plan_id: int,
    session_id: int,
    exercises: list[dict[str, Any]],
) -> WorkoutSession:
    result = await db.execute(
        select(WorkoutSession)
        .join(WorkoutPlan)
        .where(
            WorkoutSession.id == session_id,
            WorkoutPlan.id == plan_id,
            WorkoutPlan.is_published.is_(False),
        )
    )
    session = result.scalar_one()
    session.exercises = exercises
    await db.flush()
    return session