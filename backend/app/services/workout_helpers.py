from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.fitness import ProgressEntry, WorkoutPlan, WorkoutSession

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

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


async def get_active_plan(db: AsyncSession, user_id: int, *, published_only: bool = True) -> WorkoutPlan | None:
    stmt = select(WorkoutPlan).where(WorkoutPlan.user_id == user_id)
    if published_only:
        stmt = stmt.where(WorkoutPlan.is_published.is_(True))
    stmt = stmt.order_by(
        WorkoutPlan.is_active.desc(),
        WorkoutPlan.published_at.desc().nulls_last(),
        WorkoutPlan.created_at.desc(),
    ).limit(1)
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


MAX_WORKOUTS_PER_PROGRESS_DAY = 14


async def record_workout_completion_progress(
    db: AsyncSession,
    user_id: int,
    session: WorkoutSession,
) -> None:
    recorded_on = session.scheduled_on or date.today()
    result = await db.execute(
        select(ProgressEntry).where(
            ProgressEntry.user_id == user_id,
            ProgressEntry.recorded_on == recorded_on,
        )
    )
    entry = result.scalar_one_or_none()
    completion_note = f"Completed {session.day_label}"
    if entry is None:
        db.add(
            ProgressEntry(
                user_id=user_id,
                recorded_on=recorded_on,
                workouts_completed=1,
                notes=completion_note,
            )
        )
        return

    entry.workouts_completed = min(entry.workouts_completed + 1, MAX_WORKOUTS_PER_PROGRESS_DAY)
    if entry.notes:
        if completion_note not in entry.notes:
            entry.notes = f"{entry.notes}; {completion_note}"
    else:
        entry.notes = completion_note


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


def format_sessions_for_display(
    sessions: list[tuple[str, list[dict[str, Any]]]] | None = None,
    *,
    plan_sessions: list[WorkoutSession] | None = None,
) -> str:
    """Canonical exercise list — matches what clients see in session cards."""
    lines: list[str] = []
    if plan_sessions is not None:
        ordered = sorted(
            plan_sessions,
            key=lambda s: (s.scheduled_on.isoformat() if s.scheduled_on else "z", s.id),
        )
        for session in ordered:
            lines.append(session.day_label)
            lines.append(format_exercises(session.exercises))
            lines.append("")
        return "\n".join(lines).strip()
    if sessions is not None:
        for label, exercises in sessions:
            lines.append(label)
            lines.append(format_exercises(exercises))
            lines.append("")
        return "\n".join(lines).strip()
    return ""


def sessions_exercise_fingerprint(plan: WorkoutPlan | None) -> str:
    if plan is None or not plan.sessions:
        return ""
    parts: list[str] = []
    for session in sorted(plan.sessions, key=lambda s: s.id):
        for ex in session.exercises:
            parts.append(str(ex.get("name", "")))
    return "|".join(parts)


def format_plan_context_for_coach(plan: WorkoutPlan | None) -> str:
    if plan is None:
        return ""
    if not plan.sessions:
        return f"Plan title: {plan.title} (no sessions listed yet)."
    lines = [
        f"Plan title: {plan.title}",
        f"Focus: {plan.focus}",
        "Sessions (trainer-assigned — use this to answer workout questions):",
    ]
    ordered = sorted(
        plan.sessions,
        key=lambda s: (s.scheduled_on.isoformat() if s.scheduled_on else "z", s.id),
    )
    for session in ordered:
        date_part = f", date {session.scheduled_on}" if session.scheduled_on else ""
        lines.append(f"\n{session.day_label} (status: {session.status}{date_part})")
        lines.append(format_exercises(session.exercises))
    return "\n".join(lines)


def rebuild_plan_description(plan: WorkoutPlan) -> None:
    """Keep narrative + assigned session list aligned with session JSON (source of truth)."""
    desc = (plan.description or "").strip()
    base = desc.split("\n\nMira review:")[0].strip() if desc else (plan.title or "Workout plan")
    session_text = format_sessions_for_display(plan_sessions=list(plan.sessions))

    mira_body = ""
    if "\n\nMira review:" in desc:
        after_mira = desc.split("\n\nMira review:", 1)[1]
        mira_body = after_mira.split("\n\nAssigned sessions:")[0].strip()

    if mira_body:
        plan.description = f"{base}\n\nMira review:\n{mira_body}\n\nAssigned sessions:\n{session_text}"
    else:
        plan.description = f"{base}\n\nAssigned sessions:\n{session_text}"