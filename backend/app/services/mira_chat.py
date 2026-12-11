import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.fitness import FitnessProfile, WorkoutPlan
from app.models.user import User
from app.services.ai_coach import generate_coach_reply
from app.services.nutrition_plan import nutrition_plan_for_profile
from app.services.trainer_notify import (
    REQUEST_EQUIPMENT,
    REQUEST_MISSED,
    REQUEST_NUTRITION_CHANGE,
    REQUEST_PERMANENT,
    REQUEST_SCHEDULE,
    REQUEST_TEMPORARY,
    REQUEST_WORKOUT_CHANGE,
    notify_trainer,
)
from app.services.workout_helpers import (
    HOME_BODYWEIGHT_ALTERNATIVES,
    SHORT_SESSION_ALTERNATIVES,
    format_exercises,
    format_plan_context_for_coach,
    get_active_plan,
    next_pending_session,
    skip_session,
)

INTENT_MISSED = "missed_workout"
INTENT_GYM_UNAVAILABLE = "gym_unavailable"
INTENT_SHORT_TIME = "short_time"
INTENT_PERMANENT_CHANGE = "permanent_change"
INTENT_SESSION_TWEAK = "session_tweak"
INTENT_WORKOUT_CHANGE = "workout_change"
INTENT_NUTRITION_CHANGE = "nutrition_change"
INTENT_MEALS = "meals"
INTENT_PAIN = "pain"
INTENT_GENERAL = "general"

_WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)

_SESSION_TWEAK_PHRASES = (
    "temporary substitution",
    "just for today",
    "just for this session",
    "this session only",
    "for one session",
    "for today only",
)

_TRAINER_REVIEW_PHRASES = (
    "notify trainer",
    "tell my trainer",
    "tell the trainer",
    "ask my trainer",
    "ask the trainer",
    "send to trainer",
    "trainer approval",
    "trainer to review",
    "trainer to approve",
)

_GYM_EQUIPMENT_HINTS = ("barbell", "cable", "machine", "rack", "smith", "lat pulldown", "treadmill")

SKIP_NOTE = (
    "Recorded as skipped. Your trainer will propose any schedule change — "
    "we will not double your next workout automatically."
)

_CLIENT_COACH_RULES = (
    "You have READ access to the client's trainer-assigned workout program in this context. "
    "When it is present, answer questions about exercises, sets, reps, rest, and schedule from that data. "
    "Never tell the client you cannot see their program or to contact the trainer only for routine details. "
    "You may not publish or overwrite the plan; permanent edits go to the trainer via modification requests."
)


def _is_session_tweak(lower: str) -> bool:
    if any(p in lower for p in _SESSION_TWEAK_PHRASES):
        return True
    if any(day in lower for day in _WEEKDAYS) and re.search(
        r"\b(add|swap|replace|remove|drop|substitute|include)\b", lower
    ):
        return True
    if re.search(
        r"\b(add|swap|replace|remove|drop|substitute)\b.+\b(exercise|session|leg day|leg press)\b",
        lower,
    ):
        return True
    if re.search(r"\badjust\b.+\b(leg day|session|workout)\b", lower):
        return True
    if "accordingly" in lower and "workout" in lower:
        return True
    return False


def _wants_trainer_workout_review(lower: str) -> bool:
    return any(p in lower for p in _TRAINER_REVIEW_PHRASES)


def _wants_program_change(lower: str) -> bool:
    phrases = (
        "change my program",
        "change my plan",
        "change my routine",
        "update my program",
        "update my plan",
        "workout modification",
        "new program",
        "don't want to do",
        "dont want to do",
    )
    if any(p in lower for p in phrases):
        return True
    if "modify" in lower and any(w in lower for w in ("program", "plan", "routine")):
        return True
    if "change" in lower and any(w in lower for w in ("program", "plan", "routine")):
        return True
    if "modify my workout" in lower or "change my workout" in lower:
        return not _is_session_tweak(lower)
    return False


def _wants_nutrition_modification(lower: str) -> bool:
    phrases = (
        "modify my diet",
        "change my diet",
        "modify my nutrition",
        "change my nutrition",
        "modify my meal",
        "change my meal",
        "different meals",
        "nutrition modification",
        "update my diet",
        "can't eat",
        "cant eat",
        "allergic to",
    )
    if any(p in lower for p in phrases):
        return True
    return "modify" in lower and any(w in lower for w in ("diet", "nutrition", "meal", "food"))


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
    if any(p in lower for p in ("permanent change", "change the plan forever", "new program")):
        return INTENT_PERMANENT_CHANGE
    if _is_session_tweak(lower):
        return INTENT_SESSION_TWEAK
    if _wants_trainer_workout_review(lower) or _wants_program_change(lower):
        return INTENT_WORKOUT_CHANGE
    if _wants_nutrition_modification(lower):
        return INTENT_NUTRITION_CHANGE
    if any(w in lower for w in ("meal", "meals", "eat", "nutrition", "diet", "food", "recipe")):
        return INTENT_MEALS
    return INTENT_GENERAL


def _equipment_mismatches(profile: FitnessProfile, plan: WorkoutPlan | None) -> list[str]:
    if (profile.training_environment or "gym").lower() == "gym":
        return []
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


async def _load_published_plan(db: AsyncSession, user_id: int) -> WorkoutPlan | None:
    result = await db.execute(
        select(WorkoutPlan)
        .where(
            WorkoutPlan.user_id == user_id,
            WorkoutPlan.is_active.is_(True),
            WorkoutPlan.is_published.is_(True),
        )
        .options(selectinload(WorkoutPlan.sessions))
    )
    return result.scalar_one_or_none()


async def _action_context(
    db: AsyncSession,
    user: User,
    profile: FitnessProfile | None,
    intent: str,
    message: str,
    plan: WorkoutPlan | None,
) -> tuple[str, dict[str, Any]]:
    extra_system = _CLIENT_COACH_RULES
    action_notes: dict[str, Any] = {"intent": intent}

    session = next_pending_session(plan)
    program_block = format_plan_context_for_coach(plan)
    if program_block:
        extra_system += f"\n\nTRAINER-ASSIGNED PROGRAM:\n{program_block}"
    else:
        extra_system += "\n\nNo published trainer program yet — coach around profile goals; trainer will assign workouts."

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
            session_id=session.id if session else None,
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

    elif intent == INTENT_SESSION_TWEAK:
        extra_system += (
            "\nACTION: Temporary session-level tweak (add/swap/adjust exercises for a day). "
            "Reply with GitHub-flavored markdown: use ## headings, **bold**, bullet lists, and tables. "
            "Update the relevant session only. Do NOT create a trainer modification request "
            "and do NOT tell the client the trainer was notified unless they explicitly asked."
        )

    elif intent == INTENT_WORKOUT_CHANGE:
        mod = await notify_trainer(
            db,
            user,
            request_type=REQUEST_WORKOUT_CHANGE,
            description=message.strip()[:2000],
            session_id=session.id if session else None,
            proposed_changes={"source": "mira_chat", "category": "workout"},
        )
        if mod:
            extra_system += (
                f"\nACTION: Notified trainer of program change request #{mod.id}. "
                "Acknowledge the request; explain their trainer will review in Modification requests."
            )
            action_notes["modification_request_id"] = mod.id

    elif intent == INTENT_NUTRITION_CHANGE:
        mod = await notify_trainer(
            db,
            user,
            request_type=REQUEST_NUTRITION_CHANGE,
            description=message.strip()[:2000],
            session_id=None,
            proposed_changes={"source": "mira_chat", "category": "nutrition", "diet_type": profile.diet_type if profile else None},
        )
        if mod:
            extra_system += (
                f"\nACTION: Notified trainer of nutrition/diet change request #{mod.id}. "
                "Acknowledge; trainer will review in Modification requests."
            )
            action_notes["modification_request_id"] = mod.id

    elif intent == INTENT_MEALS and profile:
        nutrition = nutrition_plan_for_profile(profile)
        today = nutrition.days[0] if nutrition.days else None
        meal_lines = [f"{m.name}: {m.foods}" for m in (today.meals if today else [])[:3]]
        extra_system += (
            f"\nTraining nutrition ({nutrition.diet_type}): {nutrition.goal_summary} "
            f"Sample today — " + "; ".join(meal_lines) + f" ({nutrition.disclaimer})"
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
            f"\nNext pending session: {session.day_label}"
            f"{f' on {session.scheduled_on}' if session.scheduled_on else ''}. "
            f"Environment: {profile.training_environment}."
        )

    return extra_system, action_notes


async def process_client_chat(
    db: AsyncSession,
    user: User,
    profile: FitnessProfile | None,
    history: list[dict[str, str]],
    user_message: str,
) -> str:
    intent = classify_intent(user_message)
    plan = await _load_published_plan(db, user.id)
    action_context, _ = await _action_context(db, user, profile, intent, user_message, plan)

    assigned_program = format_plan_context_for_coach(plan)
    workout_summary = ""
    if plan:
        completed = sum(1 for s in plan.sessions if s.status == "completed")
        skipped = sum(1 for s in plan.sessions if s.status == "skipped")
        workout_summary = f"Progress: {completed} completed, {skipped} skipped sessions."

    return await generate_coach_reply(
        user,
        profile,
        history,
        user_message,
        extra_system=action_context,
        workout_summary=workout_summary,
        assigned_program=assigned_program,
        intent=intent,
    )