"""Backward-compatible entrypoint for deterministic workout generation."""

from typing import Any

from app.schemas.workout_generation import WorkoutGenerationConfig
from app.services.workout_engine.catalog import get_catalog_sync
from app.services.workout_engine.constants import DAY_LABELS
from app.services.workout_engine.generator import config_from_profile, generate_workout_plan

__all__ = ["DAY_LABELS", "build_plan_payload", "build_plan_from_config"]


def build_plan_from_config(
    config: WorkoutGenerationConfig,
    catalog: list[dict[str, Any]] | None = None,
) -> tuple[str, str, str, dict[str, Any], list[tuple[str, list[dict[str, Any]]]], list[str]]:
    result = generate_workout_plan(config, catalog or get_catalog_sync())
    return (
        result.title,
        result.description,
        result.focus,
        result.schedule,
        result.sessions,
        result.warnings,
    )


def build_plan_payload(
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
    catalog: list[dict[str, Any]] | None = None,
) -> tuple[str, str, str, dict[str, Any], list[tuple[str, list[dict[str, Any]]]]]:
    config = config_from_profile(
        primary_goal,
        fitness_level,
        weekly_workout_days,
        training_environment=training_environment,
        equipment_available=equipment_available,
        split_type=split_type,
        schedule=schedule,
        session_duration_min=session_duration_min,
        client_name=client_name,
    )
    title, description, focus, schedule_payload, sessions, warnings = build_plan_from_config(config, catalog)
    if warnings:
        description = f"{description}\n\nGeneration notes:\n" + "\n".join(f"- {w}" for w in warnings)
    return title, description, focus, schedule_payload, sessions