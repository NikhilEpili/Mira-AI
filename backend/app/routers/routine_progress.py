from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.deps import get_client_owned, get_client_user, get_trainer_user
from app.models.fitness import RoutineProgressLog, WorkoutPlan, WorkoutSession
from app.models.user import User
from app.schemas.routine_progress import (
    RoutineProgressResponse,
    RoutineProgressUpdate,
    RoutineProgressUpsert,
)
from app.services.routine_progress import (
    detect_anomalies,
    normalize_exercise_logs,
    serialize_log,
    touch_log,
)
from app.services.workout_helpers import record_workout_completion_progress

router = APIRouter(prefix="/progress/routines", tags=["progress"])


async def _session_for_client(db: AsyncSession, session_id: int, user_id: int) -> WorkoutSession:
    result = await db.execute(
        select(WorkoutSession)
        .join(WorkoutPlan)
        .where(
            WorkoutSession.id == session_id,
            WorkoutPlan.user_id == user_id,
            WorkoutPlan.is_published.is_(True),
        )
        .options(selectinload(WorkoutSession.plan))
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return session


async def _find_idempotent_log(
    db: AsyncSession, user_id: int, key: str | None
) -> RoutineProgressLog | None:
    if not key:
        return None
    result = await db.execute(
        select(RoutineProgressLog).where(
            RoutineProgressLog.user_id == user_id,
            RoutineProgressLog.idempotency_key == key,
        )
    )
    return result.scalar_one_or_none()


async def _find_session_day_log(
    db: AsyncSession, user_id: int, session_id: int, performed_on
) -> RoutineProgressLog | None:
    result = await db.execute(
        select(RoutineProgressLog).where(
            RoutineProgressLog.user_id == user_id,
            RoutineProgressLog.session_id == session_id,
            RoutineProgressLog.performed_on == performed_on,
        )
    )
    return result.scalar_one_or_none()


def _payload_exercises(body: RoutineProgressUpsert | RoutineProgressUpdate) -> list[dict]:
    return [ex.model_dump() for ex in body.exercises]


async def _apply_session_complete(
    db: AsyncSession,
    user_id: int,
    session: WorkoutSession,
    *,
    mark_complete: bool,
) -> None:
    if not mark_complete or session.status == "completed":
        return
    session.status = "completed"
    session.completed_at = datetime.now(UTC)
    await record_workout_completion_progress(db, user_id, session)


@router.get("", response_model=list[RoutineProgressResponse])
async def list_routine_progress(
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    result = await db.execute(
        select(RoutineProgressLog, WorkoutSession)
        .join(WorkoutSession, RoutineProgressLog.session_id == WorkoutSession.id)
        .where(RoutineProgressLog.user_id == user.id)
        .order_by(RoutineProgressLog.performed_on.desc(), RoutineProgressLog.updated_at.desc())
        .limit(120)
    )
    return [serialize_log(log, session) for log, session in result.all()]


@router.post("", response_model=RoutineProgressResponse)
async def upsert_routine_progress(
    body: RoutineProgressUpsert,
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    session = await _session_for_client(db, body.session_id, user.id)

    existing_by_key = await _find_idempotent_log(db, user.id, body.idempotency_key)
    if existing_by_key is not None:
        sess_result = await db.execute(select(WorkoutSession).where(WorkoutSession.id == existing_by_key.session_id))
        return serialize_log(existing_by_key, sess_result.scalar_one())

    existing = await _find_session_day_log(db, user.id, body.session_id, body.performed_on)
    if existing and body.expected_revision is not None and existing.revision != body.expected_revision:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This log was updated elsewhere. Refresh and try again.",
        )

    try:
        exercises = normalize_exercise_logs(_payload_exercises(body), session.exercises)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    anomalies = detect_anomalies(exercises, session.exercises)

    if existing is None:
        log = RoutineProgressLog(
            user_id=user.id,
            plan_id=session.plan_id,
            session_id=session.id,
            performed_on=body.performed_on,
            exercises=exercises,
            client_notes=body.client_notes,
            anomaly_flags=anomalies,
            idempotency_key=body.idempotency_key,
        )
        db.add(log)
    else:
        touch_log(
            existing,
            performed_on=body.performed_on,
            exercises=exercises,
            anomalies=anomalies,
            client_notes=body.client_notes,
        )
        log = existing

    await _apply_session_complete(db, user.id, session, mark_complete=body.mark_session_complete)
    await db.commit()
    await db.refresh(log)
    return serialize_log(log, session)


@router.put("/{log_id}", response_model=RoutineProgressResponse)
async def update_routine_progress(
    log_id: int,
    body: RoutineProgressUpdate,
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await db.execute(
        select(RoutineProgressLog, WorkoutSession)
        .join(WorkoutSession, RoutineProgressLog.session_id == WorkoutSession.id)
        .where(RoutineProgressLog.id == log_id, RoutineProgressLog.user_id == user.id)
    )
    row = result.one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Log not found")
    log, session = row

    if log.revision != body.expected_revision:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This log was updated elsewhere. Refresh and try again.",
        )

    performed_on = body.performed_on or log.performed_on
    if performed_on != log.performed_on:
        clash = await _find_session_day_log(db, user.id, log.session_id, performed_on)
        if clash is not None and clash.id != log.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another entry already exists for this routine on that date.",
            )

    try:
        exercises = normalize_exercise_logs(_payload_exercises(body), session.exercises)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    anomalies = detect_anomalies(exercises, session.exercises)
    touch_log(
        log,
        performed_on=performed_on,
        exercises=exercises,
        anomalies=anomalies,
        client_notes=body.client_notes,
    )
    await _apply_session_complete(db, user.id, session, mark_complete=body.mark_session_complete)
    await db.commit()
    await db.refresh(log)
    return serialize_log(log, session)


@router.get("/trainer/{client_public_id}", response_model=list[RoutineProgressResponse])
async def trainer_list_routine_progress(
    client: User = Depends(get_client_owned),
    _: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    result = await db.execute(
        select(RoutineProgressLog, WorkoutSession)
        .join(WorkoutSession, RoutineProgressLog.session_id == WorkoutSession.id)
        .where(RoutineProgressLog.user_id == client.id)
        .order_by(RoutineProgressLog.performed_on.desc(), RoutineProgressLog.updated_at.desc())
        .limit(200)
    )
    return [serialize_log(log, session) for log, session in result.all()]