from __future__ import annotations

from typing import Any

from app.schemas.workout_generation import ScheduleDay, WorkoutGenerationConfig
from app.services.workout_engine.constants import DAY_LABELS, GOAL_FOCUS

# Goal × frequency → split_type (auto resolution).
_GOAL_FREQUENCY_SPLIT: dict[str, dict[int, str]] = {
    "muscle_gain": {
        3: "full_body",
        4: "upper_lower",
        5: "ppl_upper_lower",
        6: "ppl",
    },
    "weight_loss": {
        3: "full_body",
        4: "upper_lower",
        5: "upper_lower",
        6: "upper_lower",
    },
    "general_fitness": {
        3: "full_body",
        4: "upper_lower",
        5: "upper_lower",
        6: "ppl",
    },
    "strength": {
        3: "full_body",
        4: "upper_lower",
        5: "upper_lower",
        6: "ppl",
    },
    "endurance": {
        3: "full_body",
        4: "full_body",
        5: "full_body",
        6: "full_body",
    },
    "hyrox": {
        3: "hyrox",
        4: "hyrox",
        5: "hyrox",
        6: "hyrox",
    },
}

_SESSION_BLUEPRINTS: dict[str, dict[int, list[dict[str, Any]]]] = {
    "full_body": {
        3: [
            {"day": "Monday", "label": "Full Body A", "muscles": ["chest", "back", "quadriceps", "shoulders"]},
            {"day": "Wednesday", "label": "Full Body B", "muscles": ["back", "hamstrings", "glutes", "core"]},
            {"day": "Friday", "label": "Full Body C", "muscles": ["chest", "quadriceps", "biceps", "triceps"]},
        ],
    },
    "upper_lower": {
        4: [
            {"day": "Monday", "label": "Upper A", "muscles": ["chest", "back", "shoulders", "biceps", "triceps"]},
            {"day": "Tuesday", "label": "Lower A", "muscles": ["quadriceps", "hamstrings", "glutes", "calves"]},
            {"day": "Thursday", "label": "Upper B", "muscles": ["chest", "back", "shoulders", "arms"]},
            {"day": "Friday", "label": "Lower B", "muscles": ["quadriceps", "hamstrings", "glutes", "core"]},
        ],
    },
    "ppl": {
        6: [
            {"day": "Monday", "label": "Push", "muscles": ["chest", "shoulders", "triceps"]},
            {"day": "Tuesday", "label": "Pull", "muscles": ["back", "biceps"]},
            {"day": "Wednesday", "label": "Legs", "muscles": ["quadriceps", "hamstrings", "glutes", "calves"]},
            {"day": "Thursday", "label": "Push", "muscles": ["chest", "shoulders", "triceps"]},
            {"day": "Friday", "label": "Pull", "muscles": ["back", "biceps"]},
            {"day": "Saturday", "label": "Legs", "muscles": ["quadriceps", "hamstrings", "glutes", "calves"]},
        ],
        3: [
            {"day": "Monday", "label": "Push", "muscles": ["chest", "shoulders", "triceps"]},
            {"day": "Wednesday", "label": "Pull", "muscles": ["back", "biceps"]},
            {"day": "Friday", "label": "Legs", "muscles": ["quadriceps", "hamstrings", "glutes", "calves"]},
        ],
    },
    "ppl_upper_lower": {
        5: [
            {"day": "Monday", "label": "Push", "muscles": ["chest", "shoulders", "triceps"]},
            {"day": "Tuesday", "label": "Pull", "muscles": ["back", "biceps"]},
            {"day": "Wednesday", "label": "Legs", "muscles": ["quadriceps", "hamstrings", "glutes", "calves"]},
            {"day": "Thursday", "label": "Upper", "muscles": ["chest", "back", "shoulders", "arms"]},
            {"day": "Friday", "label": "Lower", "muscles": ["quadriceps", "hamstrings", "glutes", "core"]},
        ],
    },
    "hyrox": {
        3: [
            {
                "day": "Monday",
                "label": "Running + sled",
                "focus_tags": ["hyrox", "running", "sled"],
                "muscles": ["quadriceps", "hamstrings"],
            },
            {
                "day": "Wednesday",
                "label": "Strength endurance",
                "focus_tags": ["hyrox", "functional"],
                "muscles": ["glutes", "back", "core"],
            },
            {
                "day": "Saturday",
                "label": "HYROX simulation",
                "focus_tags": ["hyrox", "conditioning"],
                "muscles": ["quadriceps", "shoulders"],
            },
        ],
    },
}

_WEIGHT_LOSS_EXTRA_TAGS = ["conditioning", "cardio"]
_METABOLIC_SESSION_ADDON = {"focus_tags": ["conditioning"], "muscles": ["core"]}


def resolve_split_type(config: WorkoutGenerationConfig) -> str:
    if config.split_type == "custom":
        return "custom"
    if config.split_type != "auto":
        return config.split_type
    if config.goal == "hyrox":
        return "hyrox"
    by_freq = _GOAL_FREQUENCY_SPLIT.get(config.goal, _GOAL_FREQUENCY_SPLIT["general_fitness"])
    days = config.days_per_week
    if days in by_freq:
        return by_freq[days]
    nearest = min(by_freq.keys(), key=lambda d: abs(d - days))
    return by_freq[nearest]


def build_session_plan(config: WorkoutGenerationConfig) -> list[ScheduleDay]:
    if config.split_type == "custom" and config.schedule:
        return list(config.schedule)
    if config.schedule and len(config.schedule) >= 1 and config.split_type in ("custom", "auto"):
        if any(day.muscles or day.focus_tags for day in config.schedule):
            return list(config.schedule)

    split = resolve_split_type(config)
    if split == "custom":
        return list(config.schedule)

    days = min(max(config.days_per_week, 1), 7)
    blueprint_root = _SESSION_BLUEPRINTS.get(split, _SESSION_BLUEPRINTS["full_body"])

    if days in blueprint_root:
        blueprint = blueprint_root[days]
    else:
        nearest_key = min(blueprint_root.keys(), key=lambda d: abs(d - days))
        blueprint = blueprint_root[nearest_key]
        if days > len(blueprint):
            extra = []
            for i in range(days - len(blueprint)):
                src = blueprint[i % len(blueprint)]
                extra.append({**src, "label": f"{src['label']} B"})
            blueprint = [*blueprint, *extra]
        else:
            blueprint = blueprint[:days]

    sessions: list[ScheduleDay] = []
    for index, item in enumerate(blueprint):
        day = item.get("day") or DAY_LABELS[index % len(DAY_LABELS)]
        sessions.append(
            ScheduleDay(
                day=day,
                label=item.get("label"),
                muscles=list(item.get("muscles") or []),
                focus_tags=list(item.get("focus_tags") or []),
            )
        )

    if config.goal == "weight_loss" and split in ("full_body", "upper_lower"):
        for session in sessions:
            if "conditioning" not in session.focus_tags:
                session.focus_tags.append("conditioning")

    return sessions


def focus_for_goal(goal: str) -> str:
    return GOAL_FOCUS.get(goal, "balanced")


def system_template_definitions() -> list[dict[str, Any]]:
    """Metadata rows for DB seed (`split_templates` table)."""
    rows: list[dict[str, Any]] = []
    for goal, freq_map in _GOAL_FREQUENCY_SPLIT.items():
        for days, split_type in freq_map.items():
            cfg = WorkoutGenerationConfig(goal=goal, split_type=split_type, days_per_week=days)  # type: ignore[arg-type]
            sessions = build_session_plan(cfg)
            rows.append(
                {
                    "template_key": f"{goal}_{days}d_{split_type}",
                    "name": f"{goal.replace('_', ' ').title()} — {days} days ({split_type})",
                    "goal": goal,
                    "days_per_week": days,
                    "split_type": split_type,
                    "definition": {"sessions": [s.model_dump() for s in sessions]},
                }
            )
    return rows