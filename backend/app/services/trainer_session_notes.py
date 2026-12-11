"""Apply trainer-written program notes to structured session exercises."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.models.fitness import FitnessProfile
from app.models.user import User
from app.services.ai_coach import generate_coach_reply

logger = logging.getLogger(__name__)

_SESSION_JSON_PROMPT = """You convert a trainer's workout notes into JSON only.
Return a JSON array. Each item: {"day_label": string, "exercises": [{"name": str, "sets": int, "reps": str, "rest_sec": int}]}.
Use the trainer's exercises and split exactly — do not invent a different program.
Respect gym/home equipment from the client profile.
No markdown, no commentary — JSON array only."""


async def sessions_from_trainer_notes(
    trainer: User,
    client: User,
    profile: FitnessProfile,
    trainer_notes: str,
    fallback_sessions: list[tuple[str, list[dict[str, Any]]]],
) -> list[tuple[str, list[dict[str, Any]]]]:
    notes = trainer_notes.strip()
    if len(notes) < 12:
        return fallback_sessions

    day_labels = [label for label, _ in fallback_sessions]
    user_message = (
        f"Client: {client.display_name}. Training environment: {profile.training_environment}. "
        f"Session day labels (keep order and count={len(day_labels)}): {day_labels}.\n\n"
        f"Trainer program notes:\n{notes}"
    )
    raw = await generate_coach_reply(
        client,
        profile,
        [],
        user_message,
        extra_system=_SESSION_JSON_PROMPT,
        intent="trainer_plan_draft",
    )
    parsed = _parse_sessions_json(raw, day_labels)
    if parsed is None:
        logger.info("Trainer notes did not produce valid session JSON; using rule-based plan.")
        return fallback_sessions
    return parsed


def _parse_sessions_json(
    raw: str,
    day_labels: list[str],
) -> list[tuple[str, list[dict[str, Any]]]] | None:
    text = raw.strip()
    if "[Demo mode" in text:
        return None
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    start = text.find("[")
    end = text.rfind("]")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(data, list) or not data:
        return None

    result: list[tuple[str, list[dict[str, Any]]]] = []
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            return None
        label = str(item.get("day_label") or (day_labels[index] if index < len(day_labels) else f"Session {index + 1}"))
        exercises_raw = item.get("exercises")
        if not isinstance(exercises_raw, list) or not exercises_raw:
            return None
        exercises: list[dict[str, Any]] = []
        for ex in exercises_raw:
            if not isinstance(ex, dict) or not ex.get("name"):
                return None
            exercises.append(
                {
                    "name": str(ex["name"]),
                    "sets": int(ex.get("sets") or 3),
                    "reps": str(ex.get("reps") or "10"),
                    "rest_sec": int(ex.get("rest_sec") or 60),
                }
            )
        result.append((label, exercises))

    if len(result) != len(day_labels):
        return None
    return result