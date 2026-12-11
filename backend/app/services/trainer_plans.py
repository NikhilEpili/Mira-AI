from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.attributes import flag_modified

from app.models.fitness import WorkoutPlan, WorkoutSession
from app.models.user import User
from app.services.plan_scheduling import schedule_session_dates
from app.services.trainer_plan_mira import mira_trainer_plan_brief
from app.services.trainer_session_notes import sessions_from_trainer_notes
from app.services.workout_plan_builder import _looks_like_explicit_program, build_plan_for_profile
from app.services.workout_helpers import rebuild_plan_description
from app.models.fitness import FitnessProfile


async def _load_plan_with_sessions(db: AsyncSession, plan_id: int) -> WorkoutPlan:
    loaded = await db.execute(
        select(WorkoutPlan).where(WorkoutPlan.id == plan_id).options(selectinload(WorkoutPlan.sessions))
    )
    return loaded.scalar_one()


def _sort_sessions(sessions: list[WorkoutSession]) -> list[WorkoutSession]:
    return sorted(
        sessions,
        key=lambda s: (s.scheduled_on.isoformat() if s.scheduled_on else "z", s.id),
    )


def _plan_has_pending(plan: WorkoutPlan) -> bool:
    return any(session.status == "pending" for session in plan.sessions)


def _next_schedule_start(plan: WorkoutPlan) -> date:
    anchor = date.today()
    last_scheduled: date | None = None
    for session in plan.sessions:
        if session.scheduled_on and (last_scheduled is None or session.scheduled_on > last_scheduled):
            last_scheduled = session.scheduled_on
    if last_scheduled is not None and last_scheduled >= anchor:
        return last_scheduled + timedelta(days=1)
    return anchor


async def _find_published_plan_for_client(db: AsyncSession, client_id: int) -> WorkoutPlan | None:
    result = await db.execute(
        select(WorkoutPlan)
        .where(WorkoutPlan.user_id == client_id, WorkoutPlan.is_published.is_(True))
        .order_by(
            WorkoutPlan.is_active.desc(),
            WorkoutPlan.published_at.desc().nulls_last(),
            WorkoutPlan.created_at.desc(),
        )
        .limit(1)
        .options(selectinload(WorkoutPlan.sessions))
    )
    return result.scalar_one_or_none()


async def _deactivate_sibling_plans(db: AsyncSession, client_id: int, keep_plan_id: int) -> None:
    result = await db.execute(
        select(WorkoutPlan).where(
            WorkoutPlan.user_id == client_id,
            WorkoutPlan.id != keep_plan_id,
            WorkoutPlan.is_active.is_(True),
        )
    )
    for sibling in result.scalars().all():
        sibling.is_active = False
    await db.flush()


def _apply_plan_metadata(target: WorkoutPlan, draft: WorkoutPlan) -> None:
    target.title = draft.title
    target.description = draft.description
    target.focus = draft.focus
    target.schedule = draft.schedule
    target.published_at = datetime.now(UTC)


async def _append_draft_sessions(db: AsyncSession, target: WorkoutPlan, draft: WorkoutPlan) -> None:
    draft_sessions = _sort_sessions(list(draft.sessions))
    dates = schedule_session_dates(
        [session.day_label for session in draft_sessions],
        start=_next_schedule_start(target),
    )
    for draft_session, scheduled_on in zip(draft_sessions, dates, strict=False):
        db.add(
            WorkoutSession(
                plan_id=target.id,
                day_label=draft_session.day_label,
                scheduled_on=scheduled_on,
                exercises=[dict(exercise) for exercise in draft_session.exercises],
                status="pending",
            )
        )
    _apply_plan_metadata(target, draft)
    rebuild_plan_description(target)
    await db.flush()


async def _merge_draft_into_published(db: AsyncSession, active: WorkoutPlan, draft: WorkoutPlan) -> None:
    if not _plan_has_pending(active):
        await _append_draft_sessions(db, active, draft)
        return

    _apply_plan_metadata(active, draft)

    active_sessions = _sort_sessions(list(active.sessions))
    draft_sessions = _sort_sessions(list(draft.sessions))
    schedule_start = _next_schedule_start(active)

    for index, draft_session in enumerate(draft_sessions):
        exercises_copy = [dict(exercise) for exercise in draft_session.exercises]
        if index < len(active_sessions):
            target = active_sessions[index]
            target.day_label = draft_session.day_label
            if target.status == "pending":
                target.exercises = exercises_copy
                flag_modified(target, "exercises")
            if target.scheduled_on is None:
                target.scheduled_on = draft_session.scheduled_on
        else:
            extra_dates = schedule_session_dates([draft_session.day_label], start=schedule_start)
            scheduled_on = draft_session.scheduled_on or (extra_dates[0] if extra_dates else None)
            db.add(
                WorkoutSession(
                    plan_id=active.id,
                    day_label=draft_session.day_label,
                    scheduled_on=scheduled_on,
                    exercises=exercises_copy,
                    status="pending",
                )
            )

    if len(draft_sessions) < len(active_sessions):
        for extra in active_sessions[len(draft_sessions) :]:
            if extra.status == "pending":
                await db.delete(extra)

    rebuild_plan_description(active)
    await db.flush()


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
        plan_title, description, focus, schedule, sessions, _warnings = await mira_trainer_plan_brief(
            db, trainer, client, profile, trainer_notes=trainer_notes
        )
    else:
        plan_title, description, focus, schedule, sessions, _warnings = await build_plan_for_profile(
            db,
            profile,
            client=client,
            trainer_notes=trainer_notes,
            use_mira=False,
            client_name=client.display_name,
        )
    if title:
        plan_title = title

    if trainer_notes.strip() and _looks_like_explicit_program(trainer_notes):
        sessions = await sessions_from_trainer_notes(
            trainer, client, profile, trainer_notes, sessions
        )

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
    plan = await _load_plan_with_sessions(db, plan.id)
    rebuild_plan_description(plan)
    await db.flush()
    return plan


async def _sync_active_pending_from_draft(
    db: AsyncSession,
    client_id: int,
    draft: WorkoutPlan,
) -> None:
    active = await _find_published_plan_for_client(db, client_id)
    if active is None or active.id == draft.id:
        return

    draft_sessions = _sort_sessions(list(draft.sessions))
    active_sessions = _sort_sessions(list(active.sessions))
    schedule_start = _next_schedule_start(active)

    for index, draft_session in enumerate(draft_sessions):
        exercises_copy = [dict(exercise) for exercise in draft_session.exercises]
        if index >= len(active_sessions):
            extra_dates = schedule_session_dates([draft_session.day_label], start=schedule_start)
            db.add(
                WorkoutSession(
                    plan_id=active.id,
                    day_label=draft_session.day_label,
                    scheduled_on=extra_dates[0] if extra_dates else None,
                    exercises=exercises_copy,
                    status="pending",
                )
            )
            continue
        target = active_sessions[index]
        if target.status != "pending":
            continue
        target.day_label = draft_session.day_label
        target.exercises = exercises_copy
        flag_modified(target, "exercises")

    active.title = draft.title
    active.focus = draft.focus
    active.schedule = draft.schedule
    rebuild_plan_description(active)
    rebuild_plan_description(draft)
    await db.flush()


async def publish_plan(db: AsyncSession, plan_id: int, client_id: int) -> WorkoutPlan:
    result = await db.execute(
        select(WorkoutPlan)
        .where(WorkoutPlan.id == plan_id, WorkoutPlan.user_id == client_id)
        .options(selectinload(WorkoutPlan.sessions))
    )
    draft = result.scalar_one()
    if draft.is_published:
        raise ValueError("Plan already published")

    rebuild_plan_description(draft)

    active = await _find_published_plan_for_client(db, client_id)

    if active is None:
        draft.is_published = True
        draft.is_active = True
        draft.published_at = datetime.now(UTC)
        if draft.sessions and draft.sessions[0].scheduled_on is None:
            dates = schedule_session_dates([s.day_label for s in draft.sessions])
            for session, scheduled_on in zip(draft.sessions, dates, strict=False):
                session.scheduled_on = scheduled_on
        await _deactivate_sibling_plans(db, client_id, draft.id)
        await db.flush()
        return await _load_plan_with_sessions(db, draft.id)

    await _merge_draft_into_published(db, active, draft)

    await db.execute(delete(WorkoutSession).where(WorkoutSession.plan_id == draft.id))
    await db.delete(draft)
    active.is_active = True
    await _deactivate_sibling_plans(db, client_id, active.id)
    await db.flush()

    refreshed = await db.execute(
        select(WorkoutPlan).where(WorkoutPlan.id == active.id).options(selectinload(WorkoutPlan.sessions))
    )
    return refreshed.scalar_one()


async def update_trainer_session_exercises(
    db: AsyncSession,
    plan_id: int,
    session_id: int,
    exercises: list[dict[str, Any]],
) -> WorkoutPlan:
    plan_result = await db.execute(
        select(WorkoutPlan).where(WorkoutPlan.id == plan_id).options(selectinload(WorkoutPlan.sessions))
    )
    plan = plan_result.scalar_one()
    row = next((s for s in plan.sessions if s.id == session_id), None)
    if row is None:
        raise ValueError("Session not found")
    if plan.is_published and row.status != "pending":
        raise ValueError("Only pending sessions on a shared plan can be edited")

    row.exercises = [dict(ex) for ex in exercises]
    flag_modified(row, "exercises")
    rebuild_plan_description(plan)

    if not plan.is_published:
        await _sync_active_pending_from_draft(db, plan.user_id, plan)

    await db.flush()
    return plan


async def update_draft_session_exercises(
    db: AsyncSession,
    plan_id: int,
    session_id: int,
    exercises: list[dict[str, Any]],
) -> WorkoutSession:
    plan = await update_trainer_session_exercises(db, plan_id, session_id, exercises)
    for session in plan.sessions:
        if session.id == session_id:
            return session
    raise ValueError("Session not found")