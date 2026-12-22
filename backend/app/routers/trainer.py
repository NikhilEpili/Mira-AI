from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.deps import get_client_owned, get_trainer_user
from app.models.fitness import FitnessProfile, WorkoutModificationRequest, WorkoutPlan, WorkoutSession
from app.models.user import ROLE_CLIENT, User
from app.schemas.trainer import (
    AssignWorkoutRequest,
    ClientDetailResponse,
    ClientSummary,
    CreateClientRequest,
    InviteCodeResponse,
    ModificationRequestResponse,
    ResolveModificationRequest,
    TrainerDashboardStats,
)
from app.schemas.workout import UpdateSessionExercisesRequest, WorkoutPlanResponse
from app.schemas.workout_generation import (
    PreviewWorkoutRequest,
    PreviewWorkoutResponse,
    SubstituteExerciseRequest,
    SubstituteExerciseResponse,
    WorkoutGenerationConfig,
)
from app.services.workout_engine.catalog import load_catalog_from_db
from app.services.workout_engine.substitutions import substitute_exercise
from app.services.workout_plan_builder import build_plan_for_profile, resolve_generation_config
from app.security import hash_password, new_invite_code
from app.services.equipment import normalize_equipment
from app.services.trainer_plans import (
    create_draft_plan,
    publish_plan,
    update_trainer_session_exercises,
)
from app.services.workout_helpers import get_active_plan, get_trainer_draft_plan

router = APIRouter(prefix="/trainer", tags=["trainer"])


def _week_start() -> date:
    today = date.today()
    return today - timedelta(days=today.weekday())


@router.get("/dashboard", response_model=TrainerDashboardStats)
async def trainer_dashboard(
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> TrainerDashboardStats:
    clients_result = await db.execute(
        select(User).where(User.trainer_id == trainer.id, User.role == ROLE_CLIENT)
    )
    clients = list(clients_result.scalars().all())
    client_ids = [c.id for c in clients]
    if not client_ids:
        return TrainerDashboardStats(
            total_clients=0,
            active_clients=0,
            workouts_completed_this_week=0,
            pending_modification_requests=0,
            invite_code=trainer.invite_code,
        )

    week_start = _week_start()
    completed_result = await db.execute(
        select(func.count(WorkoutSession.id))
        .join(WorkoutPlan)
        .where(
            WorkoutPlan.user_id.in_(client_ids),
            WorkoutSession.status == "completed",
            func.date(WorkoutSession.completed_at) >= week_start,
        )
    )
    completed_week = int(completed_result.scalar() or 0)

    active_result = await db.execute(
        select(func.count(func.distinct(WorkoutPlan.user_id))).where(
            WorkoutPlan.user_id.in_(client_ids),
            WorkoutPlan.is_active.is_(True),
            WorkoutPlan.is_published.is_(True),
        )
    )
    active_clients = int(active_result.scalar() or 0)

    pending_mods = await db.execute(
        select(func.count(WorkoutModificationRequest.id)).where(
            WorkoutModificationRequest.trainer_id == trainer.id,
            WorkoutModificationRequest.status == "pending",
        )
    )

    return TrainerDashboardStats(
        total_clients=len(clients),
        active_clients=active_clients,
        workouts_completed_this_week=completed_week,
        pending_modification_requests=int(pending_mods.scalar() or 0),
        invite_code=trainer.invite_code,
    )


@router.post("/invite-code/rotate", response_model=InviteCodeResponse)
async def rotate_invite_code(
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> InviteCodeResponse:
    trainer.invite_code = new_invite_code()
    await db.commit()
    await db.refresh(trainer)
    return InviteCodeResponse(invite_code=trainer.invite_code)


@router.get("/clients", response_model=list[ClientSummary])
async def list_clients(
    q: str | None = Query(default=None),
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClientSummary]:
    stmt = select(User).where(User.trainer_id == trainer.id, User.role == ROLE_CLIENT)
    if q:
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(
            or_(func.lower(User.email).like(like), func.lower(User.display_name).like(like))
        )
    result = await db.execute(stmt.order_by(User.display_name.asc()))
    clients = list(result.scalars().all())
    summaries: list[ClientSummary] = []
    for client in clients:
        profile_result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == client.id))
        profile = profile_result.scalar_one_or_none()
        plan = await get_active_plan(db, client.id, published_only=True)
        completed = skipped = pending = 0
        if plan:
            for s in plan.sessions:
                if s.status == "completed":
                    completed += 1
                elif s.status == "skipped":
                    skipped += 1
                elif s.status == "pending":
                    pending += 1
        summaries.append(
            ClientSummary(
                id=client.id,
                public_id=client.public_id,
                email=client.email,
                display_name=client.display_name,
                primary_goal=profile.primary_goal if profile else None,
                fitness_level=profile.fitness_level if profile else None,
                workouts_completed=completed,
                workouts_skipped=skipped,
                pending_sessions=pending,
            )
        )
    return summaries


@router.post("/clients", response_model=ClientSummary, status_code=status.HTTP_201_CREATED)
async def create_client(
    body: CreateClientRequest,
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> ClientSummary:
    existing = await db.execute(select(User).where(User.email == body.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    client = User(
        email=body.email.lower(),
        hashed_password=hash_password(body.password),
        display_name=body.display_name.strip(),
        role=ROLE_CLIENT,
        trainer_id=trainer.id,
        must_change_password=True,
    )
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return ClientSummary(
        id=client.id,
        public_id=client.public_id,
        email=client.email,
        display_name=client.display_name,
        primary_goal=None,
        fitness_level=None,
        workouts_completed=0,
        workouts_skipped=0,
        pending_sessions=0,
    )


@router.get("/clients/{client_public_id}", response_model=ClientDetailResponse)
async def client_detail(
    client: User = Depends(get_client_owned),
    db: AsyncSession = Depends(get_db),
) -> ClientDetailResponse:
    profile_result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == client.id))
    profile = profile_result.scalar_one_or_none()
    published = await get_active_plan(db, client.id, published_only=True)
    draft = await get_trainer_draft_plan(db, client.id)
    return ClientDetailResponse(
        id=client.id,
        public_id=client.public_id,
        email=client.email,
        display_name=client.display_name,
        profile=profile,
        active_plan=WorkoutPlanResponse.model_validate(published) if published else None,
        draft_plan=WorkoutPlanResponse.model_validate(draft) if draft else None,
    )


@router.post("/clients/{client_public_id}/preview-workout", response_model=PreviewWorkoutResponse)
async def preview_workout(
    body: PreviewWorkoutRequest,
    client: User = Depends(get_client_owned),
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> PreviewWorkoutResponse:
    profile_result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == client.id))
    profile = profile_result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Client profile missing")

    if body.primary_goal:
        profile.primary_goal = body.primary_goal
    if body.fitness_level:
        profile.fitness_level = body.fitness_level
    if body.weekly_workout_days:
        profile.weekly_workout_days = body.weekly_workout_days
    if body.training_environment:
        profile.training_environment = body.training_environment
    if body.equipment_available is not None:
        profile.equipment_available = body.equipment_available

    override = body.generation_config
    notes = body.trainer_request or ""
    if override is None and notes.strip():
        override = await resolve_generation_config(
            profile,
            client=client,
            trainer_notes=notes,
            use_mira=True,
            client_name=client.display_name,
        )

    title, _desc, focus, schedule, sessions, warnings = await build_plan_for_profile(
        db,
        profile,
        client=client,
        trainer_notes=notes,
        use_mira=bool(notes.strip()),
        client_name=client.display_name,
        generation_config=override,
    )
    session_payload = [
        {"day_label": label, "exercises": exercises} for label, exercises in sessions
    ]
    return PreviewWorkoutResponse(
        title=title,
        focus=focus,
        warnings=warnings,
        generation_config=schedule.get("generation_config", {}),
        sessions=session_payload,
    )


@router.post("/substitute-exercise", response_model=SubstituteExerciseResponse)
async def suggest_substitute_exercise(
    body: SubstituteExerciseRequest,
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> SubstituteExerciseResponse:
    catalog = await load_catalog_from_db(db)
    config = WorkoutGenerationConfig()
    return substitute_exercise(
        config,
        body.exercise_name,
        session_muscles=body.session_muscles,
        catalog=catalog,
    )


@router.post("/clients/{client_public_id}/assign-workout", response_model=WorkoutPlanResponse)
async def assign_workout(
    body: AssignWorkoutRequest,
    client: User = Depends(get_client_owned),
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> WorkoutPlan:
    profile_result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == client.id))
    profile = profile_result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Client profile missing")

    if body.primary_goal:
        profile.primary_goal = body.primary_goal
    if body.fitness_level:
        profile.fitness_level = body.fitness_level
    if body.weekly_workout_days:
        profile.weekly_workout_days = body.weekly_workout_days
    if body.training_environment:
        profile.training_environment = body.training_environment
    profile.equipment_available = normalize_equipment(
        profile.training_environment,
        profile.equipment_available,
    )

    plan = await create_draft_plan(
        db,
        client,
        trainer,
        profile,
        title=body.title,
        trainer_notes=body.trainer_notes or "",
        use_mira=body.use_mira,
    )
    await db.commit()
    loaded = await db.execute(
        select(WorkoutPlan).where(WorkoutPlan.id == plan.id).options(selectinload(WorkoutPlan.sessions))
    )
    return loaded.scalar_one()


@router.post("/plans/{plan_id}/publish", response_model=WorkoutPlanResponse)
async def publish_workout_plan(
    plan_id: int,
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> WorkoutPlan:
    plan_row = await db.execute(select(WorkoutPlan).where(WorkoutPlan.id == plan_id))
    plan = plan_row.scalar_one_or_none()
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    client = await db.execute(
        select(User).where(User.id == plan.user_id, User.trainer_id == trainer.id, User.role == ROLE_CLIENT)
    )
    if client.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your client plan")
    try:
        published = await publish_plan(db, plan_id, plan.user_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    published_id = published.id
    await db.commit()
    loaded = await db.execute(
        select(WorkoutPlan).where(WorkoutPlan.id == published_id).options(selectinload(WorkoutPlan.sessions))
    )
    return loaded.scalar_one()


@router.patch("/plans/{plan_id}/sessions/{session_id}", response_model=WorkoutPlanResponse)
async def edit_draft_session(
    plan_id: int,
    session_id: int,
    body: UpdateSessionExercisesRequest,
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> WorkoutPlan:
    plan_row = await db.execute(select(WorkoutPlan).where(WorkoutPlan.id == plan_id))
    plan = plan_row.scalar_one_or_none()
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    client_check = await db.execute(
        select(User.id).where(User.id == plan.user_id, User.trainer_id == trainer.id)
    )
    if client_check.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your client plan")
    try:
        updated = await update_trainer_session_exercises(db, plan_id, session_id, body.exercises)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    await db.commit()
    loaded = await db.execute(
        select(WorkoutPlan).where(WorkoutPlan.id == updated.id).options(selectinload(WorkoutPlan.sessions))
    )
    return loaded.scalar_one()


@router.get("/modification-requests", response_model=list[ModificationRequestResponse])
async def list_modification_requests(
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> list[ModificationRequestResponse]:
    result = await db.execute(
        select(WorkoutModificationRequest)
        .where(WorkoutModificationRequest.trainer_id == trainer.id)
        .order_by(WorkoutModificationRequest.created_at.desc())
        .limit(50)
    )
    mods = list(result.scalars().all())
    responses: list[ModificationRequestResponse] = []
    for mod in mods:
        client_result = await db.execute(select(User).where(User.id == mod.client_id))
        client = client_result.scalar_one()
        responses.append(
            ModificationRequestResponse(
                id=mod.id,
                client_id=mod.client_id,
                client_name=client.display_name,
                session_id=mod.session_id,
                request_type=mod.request_type,
                description=mod.description,
                proposed_changes=mod.proposed_changes,
                status=mod.status,
                trainer_response=mod.trainer_response,
                created_at=mod.created_at,
            )
        )
    return responses


async def _resolve_mod(
    mod_id: int,
    trainer: User,
    db: AsyncSession,
    *,
    approved: bool,
    body: ResolveModificationRequest,
) -> ModificationRequestResponse:
    result = await db.execute(
        select(WorkoutModificationRequest).where(
            WorkoutModificationRequest.id == mod_id,
            WorkoutModificationRequest.trainer_id == trainer.id,
        )
    )
    mod = result.scalar_one_or_none()
    if mod is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    mod.status = "approved" if approved else "rejected"
    mod.trainer_response = body.trainer_response
    mod.resolved_at = datetime.now(UTC)
    await db.commit()
    client_result = await db.execute(select(User).where(User.id == mod.client_id))
    client = client_result.scalar_one()
    return ModificationRequestResponse(
        id=mod.id,
        client_id=mod.client_id,
        client_name=client.display_name,
        session_id=mod.session_id,
        request_type=mod.request_type,
        description=mod.description,
        proposed_changes=mod.proposed_changes,
        status=mod.status,
        trainer_response=mod.trainer_response,
        created_at=mod.created_at,
    )


@router.post("/modification-requests/{mod_id}/approve", response_model=ModificationRequestResponse)
async def approve_modification(
    mod_id: int,
    body: ResolveModificationRequest,
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> ModificationRequestResponse:
    return await _resolve_mod(mod_id, trainer, db, approved=True, body=body)


@router.post("/modification-requests/{mod_id}/reject", response_model=ModificationRequestResponse)
async def reject_modification(
    mod_id: int,
    body: ResolveModificationRequest,
    trainer: User = Depends(get_trainer_user),
    db: AsyncSession = Depends(get_db),
) -> ModificationRequestResponse:
    return await _resolve_mod(mod_id, trainer, db, approved=False, body=body)