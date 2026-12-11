from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fitness import FitnessProfile
from app.models.user import User
from app.services.ai_coach import generate_coach_reply
from app.services.workout_generator import build_plan_payload
from app.services.workout_helpers import format_sessions_for_display

TRAINER_PLAN_PROMPT = """You are helping a human trainer review a workout plan draft for their client.
The exact exercises per session are provided separately — do NOT invent, substitute, or list different exercises.
Write 3-5 sentences on: weekly structure rationale, progression for their level/goal, and any injury or environment notes.
Do not include meal or nutrition advice (nutrition lives on a separate screen).
Flag equipment issues only if the listed exercises conflict with the client's environment.
Never prescribe medical treatment or extreme diets."""


async def mira_trainer_plan_brief(
    db: AsyncSession,
    trainer: User,
    client: User,
    profile: FitnessProfile,
    *,
    trainer_notes: str = "",
) -> tuple[str, str, str, dict[str, Any], list[tuple[str, list[dict[str, Any]]]]]:
    title, description, focus, schedule, sessions = build_plan_payload(
        profile.primary_goal,
        profile.fitness_level,
        profile.weekly_workout_days,
        training_environment=profile.training_environment,
        equipment_available=profile.equipment_available,
    )

    session_text = format_sessions_for_display(sessions)
    user_message = (
        f"Draft review for client {client.display_name}. "
        f"Trainer notes: {trainer_notes or 'None'}. "
        f"Plan title: {title}.\n\n"
        f"Assigned exercises (authoritative — do not change these in your reply):\n{session_text}"
    )
    brief = await generate_coach_reply(
        client,
        profile,
        [],
        user_message,
        extra_system=TRAINER_PLAN_PROMPT,
        workout_summary="",
        intent="trainer_plan_draft",
    )
    description = (
        f"{description}\n\nMira review:\n{brief.strip()}\n\n"
        f"Assigned sessions:\n{session_text}"
    )
    return title, description, focus, schedule, sessions