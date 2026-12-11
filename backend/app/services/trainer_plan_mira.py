from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fitness import FitnessProfile
from app.models.user import User
from app.services.ai_coach import generate_coach_reply
from app.services.nutrition_policy import INDIAN_NUTRITION_POLICY
from app.services.workout_generator import build_plan_payload

TRAINER_PLAN_PROMPT = """You are helping a human trainer draft a workout plan for their client.
Do NOT assign the plan to the client yourself. Summarize the plan rationale in 3-5 sentences.
List any equipment mismatches between assigned exercises and the client's available equipment.
Flag injuries/allergies constraints. Never prescribe extreme diets or medical treatment.
""" + " " + INDIAN_NUTRITION_POLICY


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
    )
    if profile.training_environment == "home":
        sessions = [(label, ex[:3]) for label, ex in sessions]

    user_message = (
        f"Draft review for client {client.display_name}. "
        f"Trainer notes: {trainer_notes or 'None'}. "
        f"Proposed plan title: {title}. "
        f"Sessions: {[label for label, _ in sessions]}."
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
    description = f"{description}\n\nMira review:\n{brief}"
    return title, description, focus, schedule, sessions