import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.fitness import FitnessProfile, WorkoutPlan
from app.models.user import User
from app.services.ai_coach import generate_coach_reply
from app.services.meal_suggestions import meal_suggestions_for_profile
from app.services.trainer_notify import (
    REQUEST_EQUIPMENT,
    REQUEST_MISSED,
    REQUEST_PERMANENT,
    REQUEST_SCHEDULE,
    REQUEST_TEMPORARY,
    notify_trainer,
)
from app.services.workout_helpers import (
    HOME_BODYWEIGHT_ALTERNATIVES,
    SHORT_SESSION_ALTERNATIVES,
    format_exercises,
    get_active_plan,
    next_pending_session,
    skip_session,
)

INTENT_MISSED = "missed_workout"
INTENT_GYM_UNAVAILABLE = "gym_unavailable"
INTENT_SHORT_TIME = "short_time"
INTENT_PERMANENT_CHANGE = "permanent_change"
INTENT_MEALS = "meals"
INTENT_PAIN = "pain"
INTENT_GENERAL = "general"

_GYM_EQUIPMENT_HINTS = ("barbell", "cable", "machine", "rack", "smith", "lat pulldown", "treadmill")

SKIP_NOTE = (
    "Recorded as skipped. Your trainer will propose any schedule change — "
    "we will not double your next workout automatically."
)


def classify_intent(message: str) -> str:
    lower = message.lower()
    if any(w in lower for w in ("hurt", "pain", "injury", "injured", "sharp pain")):
        return INTENT_PAIN
    if any(p in lower for p in ("skip today", "miss today", "cannot exercise today", "can't workout today")):
        return INTENT_MISSED
    if re.search(r"\b(cannot|can't|cant|won't|unable)\b.*\b(gym|train|workout|exercise)\b", lower):
        return INTENT_GYM_UNAVAILABLE
    if any(p in lower for p in ("only have", "short on time", "25 minute", "20 minute", "30 minute", "no time")):
        return INTENT_SHORT_TIME
    if any(p in lower for p in ("permanent change", "change my program", "change the plan forever", "new program")):
        return INTENT_PERMANENT_CHANGE
    if any(w in lower for w in ("meal", "meals", "eat", "nutrition", "diet", "food", "recipe")):
        return INTENT_MEALS
    return INTENT_GENERAL


def _equipment_mismatches(profile: FitnessProfile, plan: WorkoutPlan | None) -> list[str]:
    if plan is None:
        return []
    available = {e.lower() for e in (profile.equipment_available or [])}
    if not available:
        return []
    flagged: list[str] = []
    for session in plan.sessions:
        for ex in session.exercises:
            name = str(ex.get("name", "")).lower()
            for hint in _GYM_EQUIPMENT_HINTS:
                if hint in name and not any(hint in a or "gym" in a for a in available):
                    flagged.append(ex.get("name", "Unknown exercise"))
    return sorted(set(flagged))


async def _action_context(
    db: AsyncSession,
    user: User,
    profile: FitnessProfile | None,
    intent: str,
    message: str,
) -> tuple[str, dict[str, Any]]:
    extra_system = (
        "CLIENT ROLE: Mira does not author or publish workout plans. "
        "The trainer assigns programs. Answer questions about the assigned plan, "
        "suggest temporary options within trainer rules, and route permanent changes to the trainer. "
        "Never double the next workout after a miss. Never reschedule without trainer approval."
    )
    action_notes: dict[str, Any] = {"intent": intent}

    plan = await get_active_plan(db, user.id, published_only=True)
    session = next_pending_session(plan)

    if intent == INTENT_MISSED and session:
        reason = message.strip()[:500]
        await skip_session(db, session, reason, SKIP_NOTE)
        await notify_trainer(
            db,
            user,
            request_type=REQUEST_MISSED,
            description=f"Mira logged missed session '{session.day_label}': {reason}",
            session_id=session.id,
        )
        await notify_trainer(
            db,
            user,
            request_type=REQUEST_SCHEDULE,
            description="Trainer: please offer a reasonable schedule adjustment (no auto volume doubling).",
            session_id=session.id,
        )
        extra_system += (
            f"\nACTION: Skipped '{session.day_label}'. Notified trainer for schedule adjustment. "
            f"Optional home ideas (client may do if trainer agrees):\n{format_exercises(HOME_BODYWEIGHT_ALTERNATIVES)}"
        )
        action_notes["skipped_session_id"] = session.id

    elif intent == INTENT_GYM_UNAVAILABLE and session:
        alt = HOME_BODYWEIGHT_ALTERNATIVES
        await notify_trainer(
            db,
            user,
            request_type=REQUEST_TEMPORARY,
            description=f"Gym unavailable — client asked: {message.strip()[:500]}",
            session_id=session.id,
            proposed_changes={"suggested_home_alternatives": alt},
        )
        extra_system += (
            f"\nACTION: Suggested temporary home alternatives (trainer approval if outside limits):\n"
            f"{format_exercises(alt)}\nDo NOT modify the assigned plan."
        )

    elif intent == INTENT_SHORT_TIME and session:
        short = SHORT_SESSION_ALTERNATIVES
        await notify_trainer(
            db,
            user,
            request_type=REQUEST_TEMPORARY,
            description=f"Short on time — client asked: {message.strip()[:500]}",
            session_id=session.id,
            proposed_changes={"suggested_short_session": short},
        )
        extra_system += (
            f"\nACTION: Proposed ~20 min temporary session pending trainer approval:\n"
            f"{format_exercises(short)}"
        )

    elif intent == INTENT_PERMANENT_CHANGE:
        mod = await notify_trainer(
            db,
            user,
            request_type=REQUEST_PERMANENT,
            description=message.strip()[:2000],
            session_id=session.id if session else None,
            proposed_changes={"source": "mira_chat"},
        )
        if mod:
            extra_system += f"\nACTION: Created trainer approval request #{mod.id} for permanent program change."
            action_notes["modification_request_id"] = mod.id

    elif intent == INTENT_MEALS and profile:
        meals = meal_suggestions_for_profile(profile)
        extra_system += (
            f"\nMeal ideas ({meals.diet_type}): " + "; ".join(meals.suggestions) + f" ({meals.disclaimer})"
        )

    elif intent == INTENT_PAIN:
        extra_system += (
            "\nSAFETY: Do not train through sharp pain. Suggest stopping aggravating movements "
            "and seeking qualified medical advice for concerning symptoms."
        )

    if profile and plan and (intent == INTENT_GYM_UNAVAILABLE or "equipment" in message.lower()):
        mismatches = _equipment_mismatches(profile, plan)
        if mismatches:
            await notify_trainer(
                db,
                user,
                request_type=REQUEST_EQUIPMENT,
                description=(
                    "Client may lack equipment for assigned exercises: " + ", ".join(mismatches)
                ),
                session_id=session.id if session else None,
                proposed_changes={"exercises": mismatches, "client_equipment": profile.equipment_available},
            )
            extra_system += f"\nEquipment flags for trainer: {', '.join(mismatches)}."

    if plan and session and profile:
        extra_system += (
            f"\nAssigned plan: {plan.title}. Next session: {session.day_label}"
            f"{f' on {session.scheduled_on}' if session.scheduled_on else ''}. "
            f"Environment: {profile.training_environment}. Equipment: {profile.equipment_available}."
        )
    elif profile and plan is None:
        extra_system += "\nNo published plan yet — remind client their trainer will share the program."

    return extra_system, action_notes


async def process_client_chat(
    db: AsyncSession,
    user: User,
    profile: FitnessProfile | None,
    history: list[dict[str, str]],
    user_message: str,
) -> str:
    intent = classify_intent(user_message)
    action_context, _ = await _action_context(db, user, profile, intent, user_message)

    workout_summary = ""
    if profile:
        plan_result = await db.execute(
            select(WorkoutPlan)
            .where(
                WorkoutPlan.user_id == user.id,
                WorkoutPlan.is_active.is_(True),
                WorkoutPlan.is_published.is_(True),
            )
            .options(selectinload(WorkoutPlan.sessions))
        )
        plan = plan_result.scalar_one_or_none()
        if plan:
            completed = sum(1 for s in plan.sessions if s.status == "completed")
            skipped = sum(1 for s in plan.sessions if s.status == "skipped")
            workout_summary = f"Published plan progress: {completed} completed, {skipped} skipped."

    return await generate_coach_reply(
        user,
        profile,
        history,
        user_message,
        extra_system=action_context,
        workout_summary=workout_summary,
        intent=intent,
    )