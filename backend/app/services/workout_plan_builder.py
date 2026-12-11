from __future__ import annotations

import re
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fitness import FitnessProfile
from app.models.user import User
from app.schemas.workout_generation import WorkoutGenerationConfig
from app.services.ai_coach import generate_coach_reply
from app.services.workout_engine.catalog import load_catalog_from_db
from app.services.workout_engine.generator import config_from_profile, generate_workout_plan
from app.services.workout_engine.parsing import parse_prompt_for_llm, parse_trainer_request, parse_trainer_request_rules


def _needs_llm_parse(notes: str, profile: FitnessProfile) -> bool:
    ruled = parse_trainer_request_rules(notes, profile)
    if ruled is None:
        return True
    if ruled.schedule:
        return False
    if ruled.split_type in ("hyrox", "custom"):
        return False
    if ruled.goal != profile.primary_goal:
        return False
    return len(notes) > 80


def _looks_like_explicit_program(notes: str) -> bool:
    lower = notes.lower()
    return bool(re.search(r"\b\d+\s*x\s*\d+\b", lower) or "sets" in lower or "reps" in lower)


async def _llm_parse_trainer_request(
    client: User,
    profile: FitnessProfile,
    trainer_notes: str,
) -> str:
    return await generate_coach_reply(
        client,
        profile,
        [],
        f"Trainer request:\n{trainer_notes}",
        extra_system=parse_prompt_for_llm(),
        intent="trainer_plan_draft",
    )


async def resolve_generation_config(
    profile: FitnessProfile,
    *,
    client: User | None = None,
    trainer_notes: str = "",
    use_mira: bool = True,
    client_name: str | None = None,
    override: WorkoutGenerationConfig | None = None,
) -> WorkoutGenerationConfig:
    if override is not None:
        return override

    base = config_from_profile(
        profile.primary_goal,
        profile.fitness_level,
        profile.weekly_workout_days,
        training_environment=profile.training_environment,
        equipment_available=profile.equipment_available,
        client_name=client_name,
    )

    notes = trainer_notes.strip()
    if not notes:
        return base

    llm_json: str | None = None
    if use_mira and client is not None and _needs_llm_parse(notes, profile):
        llm_json = await _llm_parse_trainer_request(client, profile, notes)

    return await parse_trainer_request(
        notes,
        profile,
        client_name=client_name,
        llm_json=llm_json,
    )


async def build_plan_for_profile(
    db: AsyncSession,
    profile: FitnessProfile,
    *,
    client: User | None = None,
    trainer_notes: str = "",
    use_mira: bool = True,
    client_name: str | None = None,
    generation_config: WorkoutGenerationConfig | None = None,
) -> tuple[str, str, str, dict[str, Any], list[tuple[str, list[dict[str, Any]]]], list[str]]:
    catalog = await load_catalog_from_db(db)
    config = await resolve_generation_config(
        profile,
        client=client,
        trainer_notes=trainer_notes,
        use_mira=use_mira,
        client_name=client_name,
        override=generation_config,
    )
    result = generate_workout_plan(config, catalog)
    description = result.description
    if result.warnings:
        description = f"{description}\n\nGeneration notes:\n" + "\n".join(f"- {w}" for w in result.warnings)
    return (
        result.title,
        description,
        result.focus,
        result.schedule,
        result.sessions,
        result.warnings,
    )