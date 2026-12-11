from __future__ import annotations

import json
import re
from typing import Any

from app.models.fitness import FitnessProfile
from app.schemas.workout_generation import ScheduleDay, WorkoutGenerationConfig

_WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)

_MUSCLE_PATTERN = re.compile(
    r"\b(chest|shoulders?|back|biceps?|triceps?|legs?|quads?|quadriceps|hamstrings?|glutes?|calves|arms?|core)\b",
    re.IGNORECASE,
)

_GOAL_KEYWORDS: list[tuple[str, str]] = [
    ("hyrox", "hyrox"),
    ("muscle gain", "muscle_gain"),
    ("build muscle", "muscle_gain"),
    ("hypertrophy", "muscle_gain"),
    ("weight loss", "weight_loss"),
    ("fat loss", "weight_loss"),
    ("lose weight", "weight_loss"),
    ("general fitness", "general_fitness"),
    ("endurance", "endurance"),
    ("strength", "strength"),
]

_WEEKDAY_SPLIT = re.compile(
    r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    re.IGNORECASE,
)


def _parse_goal(text: str, profile: FitnessProfile) -> str:
    lower = text.lower()
    for phrase, goal in _GOAL_KEYWORDS:
        if phrase in lower:
            return goal
    return profile.primary_goal


def _parse_days_per_week(text: str, profile: FitnessProfile) -> int:
    match = re.search(r"(\d)\s*[- ]?\s*day", text.lower())
    if match:
        return min(7, max(1, int(match.group(1))))
    match = re.search(r"\b([3-6])\s*days?\b", text.lower())
    if match:
        return int(match.group(1))
    return profile.weekly_workout_days


def _parse_environment(text: str, profile: FitnessProfile) -> str:
    lower = text.lower()
    if "full gym" in lower or "has access to a gym" in lower or "commercial gym" in lower:
        return "gym"
    if "home" in lower or "no gym" in lower:
        return "home"
    return profile.training_environment


def _muscles_from_fragment(fragment: str) -> list[str]:
    found: list[str] = []
    for match in _MUSCLE_PATTERN.finditer(fragment):
        token = match.group(1).lower()
        if token.startswith("shoulder"):
            token = "shoulders"
        elif token in ("quad", "quads"):
            token = "quadriceps"
        elif token in ("leg", "legs"):
            token = "legs"
        elif token in ("arm", "arms"):
            token = "arms"
        elif token in ("bicep",):
            token = "biceps"
        elif token in ("tricep",):
            token = "triceps"
        if token not in found:
            found.append(token)
    return found


def _parse_custom_schedule(text: str) -> list[ScheduleDay]:
    if not any(day in text.lower() for day in _WEEKDAYS):
        return []

    parts = _WEEKDAY_SPLIT.split(text)
    if len(parts) < 3:
        return []

    schedule: list[ScheduleDay] = []
    index = 1
    while index < len(parts) - 1:
        day = parts[index].capitalize()
        fragment = parts[index + 1]
        muscles = _muscles_from_fragment(fragment)
        if muscles:
            schedule.append(
                ScheduleDay(
                    day=day,
                    muscles=muscles,
                    label=", ".join(m.replace("_", " ").title() for m in muscles),
                )
            )
        index += 2

    return schedule


def parse_trainer_request_rules(
    text: str,
    profile: FitnessProfile,
    *,
    client_name: str | None = None,
) -> WorkoutGenerationConfig | None:
    stripped = text.strip()
    if len(stripped) < 8:
        return None

    goal = _parse_goal(stripped, profile)
    days = _parse_days_per_week(stripped, profile)
    environment = _parse_environment(stripped, profile)
    custom = _parse_custom_schedule(stripped)

    split_type = "custom" if custom else "auto"
    if "hyrox" in stripped.lower():
        split_type = "hyrox"
        goal = "hyrox"

    return WorkoutGenerationConfig(
        goal=goal,  # type: ignore[arg-type]
        split_type=split_type,  # type: ignore[arg-type]
        days_per_week=max(days, len(custom)) if custom else days,
        schedule=custom,
        environment=environment,
        equipment=list(profile.equipment_available or []),
        fitness_level=profile.fitness_level,
        session_duration_min=60,
        client_name=client_name,
    )


_PARSE_JSON_PROMPT = """Extract workout generation settings as JSON only.
Schema:
{
  "goal": "muscle_gain|weight_loss|general_fitness|strength|endurance|hyrox",
  "split_type": "auto|full_body|upper_lower|ppl|ppl_upper_lower|hyrox|custom",
  "days_per_week": 1-7,
  "schedule": [{"day":"Monday","muscles":["chest","shoulders"],"label":"optional"}],
  "environment": "gym|home",
  "session_duration_min": 20-120
}
Use custom schedule when trainer specifies weekdays and muscle groups. No markdown."""


async def parse_trainer_request(
    text: str,
    profile: FitnessProfile,
    *,
    client_name: str | None = None,
    llm_json: str | None = None,
) -> WorkoutGenerationConfig:
    ruled = parse_trainer_request_rules(text, profile, client_name=client_name)
    if ruled is not None and (ruled.schedule or ruled.split_type == "hyrox" or ruled.goal != profile.primary_goal):
        return ruled

    if llm_json:
        parsed = _config_from_llm_json(llm_json, profile, client_name=client_name)
        if parsed is not None:
            return parsed

    if ruled is not None:
        return ruled

    return WorkoutGenerationConfig(
        goal=profile.primary_goal,  # type: ignore[arg-type]
        split_type="auto",
        days_per_week=profile.weekly_workout_days,
        environment=profile.training_environment,
        equipment=list(profile.equipment_available or []),
        fitness_level=profile.fitness_level,
        client_name=client_name,
    )


def _config_from_llm_json(
    raw: str,
    profile: FitnessProfile,
    *,
    client_name: str | None = None,
) -> WorkoutGenerationConfig | None:
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data: dict[str, Any] = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None

    schedule_raw = data.get("schedule") or []
    schedule = [ScheduleDay.model_validate(item) for item in schedule_raw if isinstance(item, dict)]

    return WorkoutGenerationConfig(
        goal=data.get("goal") or profile.primary_goal,
        split_type=data.get("split_type") or ("custom" if schedule else "auto"),
        days_per_week=int(data.get("days_per_week") or profile.weekly_workout_days),
        schedule=schedule,
        environment=data.get("environment") or profile.training_environment,
        equipment=list(profile.equipment_available or []),
        fitness_level=profile.fitness_level,
        session_duration_min=int(data.get("session_duration_min") or 60),
        client_name=client_name,
    )


def parse_prompt_for_llm() -> str:
    return _PARSE_JSON_PROMPT