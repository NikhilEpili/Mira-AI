from __future__ import annotations

from typing import Any

from app.schemas.workout_generation import GenerationResult, WorkoutGenerationConfig
from app.services.equipment import normalize_equipment
from app.services.workout_engine.catalog import get_catalog_sync
from app.services.workout_engine.constants import DAY_LABELS
from app.services.workout_engine.selector import select_for_session
from app.services.workout_engine.templates import build_session_plan, focus_for_goal, resolve_split_type
from app.services.workout_engine.volume import validate_plan


def config_from_profile(
    primary_goal: str,
    fitness_level: str,
    weekly_workout_days: int,
    *,
    training_environment: str = "gym",
    equipment_available: list[str] | None = None,
    split_type: str = "auto",
    schedule: list[dict[str, Any]] | None = None,
    session_duration_min: int = 60,
    client_name: str | None = None,
) -> WorkoutGenerationConfig:
    env = (training_environment or "gym").lower()
    equipment = normalize_equipment(env, equipment_available)
    from app.schemas.workout_generation import ScheduleDay

    schedule_days: list[ScheduleDay] = []
    if schedule:
        for item in schedule:
            schedule_days.append(ScheduleDay.model_validate(item))

    allowed_goals = {
        "general_fitness",
        "weight_loss",
        "muscle_gain",
        "endurance",
        "strength",
        "hyrox",
    }
    goal = primary_goal if primary_goal in allowed_goals else "general_fitness"

    allowed_splits = {
        "auto",
        "full_body",
        "upper_lower",
        "ppl",
        "ppl_upper_lower",
        "hyrox",
        "custom",
    }
    resolved_split = split_type if split_type in allowed_splits else "auto"

    return WorkoutGenerationConfig(
        goal=goal,  # type: ignore[arg-type]
        split_type=resolved_split,  # type: ignore[arg-type]
        days_per_week=weekly_workout_days,
        schedule=schedule_days,
        environment=env,
        equipment=equipment,
        fitness_level=fitness_level,
        session_duration_min=session_duration_min,
        client_name=client_name,
    )


def generate_workout_plan(
    config: WorkoutGenerationConfig,
    catalog: list[dict[str, Any]] | None = None,
) -> GenerationResult:
    pool = catalog if catalog is not None else get_catalog_sync()
    if not pool:
        return GenerationResult(
            title="MIRA Plan — catalog empty",
            description="Exercise catalog is not loaded.",
            focus="balanced",
            schedule={},
            sessions=[],
            warnings=["Exercise catalog is empty — run exercise seed or import catalog JSON."],
            generation_config=config.model_dump(),
        )

    split_resolved = resolve_split_type(config)
    session_plan = build_session_plan(config)
    if not session_plan:
        session_plan = build_session_plan(
            config.model_copy(update={"split_type": "full_body", "days_per_week": config.days_per_week})
        )

    focus = focus_for_goal(config.goal)
    days = len(session_plan)
    env_label = config.environment if config.environment != "gym" else "gym"
    split_label = split_resolved.replace("_", " ").title()
    title = f"MIRA {focus.replace('_', ' ').title()} — {days} days/week ({split_label}, {env_label})"
    if config.client_name:
        title = f"{title} — {config.client_name}"

    description = (
        f"Generated for {config.fitness_level} level; goal {config.goal.replace('_', ' ')}; "
        f"{config.session_duration_min} min sessions."
    )

    used_names: set[str] = set()
    sessions: list[tuple[str, list[dict[str, Any]]]] = []
    warnings: list[str] = []

    for index, day_plan in enumerate(session_plan):
        label_suffix = day_plan.label or f"Session {index + 1}"
        day_name = day_plan.day if day_plan.day in DAY_LABELS else DAY_LABELS[index % len(DAY_LABELS)]
        day_label = f"{day_name} — {label_suffix}"
        exercises, session_warnings = select_for_session(config, day_plan, pool, used_names=used_names)
        warnings.extend(session_warnings)
        sessions.append((day_label, exercises))

    warnings.extend(validate_plan(config, sessions))

    schedule_payload = {
        "days_per_week": days,
        "fitness_level": config.fitness_level,
        "primary_goal": config.goal,
        "training_environment": config.environment,
        "equipment": config.equipment,
        "split_type": split_resolved,
        "generation_config": config.model_dump(),
        "warnings": warnings,
    }

    return GenerationResult(
        title=title,
        description=description,
        focus=focus,
        schedule=schedule_payload,
        sessions=sessions,
        warnings=warnings,
        generation_config=config.model_dump(),
    )