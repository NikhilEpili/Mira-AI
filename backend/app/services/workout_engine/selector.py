from __future__ import annotations

from typing import Any

from app.schemas.workout_generation import WorkoutGenerationConfig, ScheduleDay
from app.services.equipment import equipment_tokens_satisfied, normalize_equipment
from app.services.workout_engine.constants import (
    BEGINNER_EXERCISES_PER_MUSCLE,
    DEFAULT_EXERCISES_PER_MUSCLE,
    DIFFICULTY_RANK,
    MUSCLE_ALIASES,
)
from app.services.workout_engine.volume import max_exercises_for_session, prescribe_sets_reps


def expand_muscles(muscles: list[str]) -> list[str]:
    expanded: list[str] = []
    seen: set[str] = set()
    for muscle in muscles:
        key = muscle.lower().strip()
        targets = MUSCLE_ALIASES.get(key, [key])
        for slug in targets:
            if slug not in seen:
                expanded.append(slug)
                seen.add(slug)
    return expanded


def _difficulty_ok(level: str, exercise_difficulty: str) -> bool:
    user_rank = DIFFICULTY_RANK.get(level, 0)
    ex_rank = DIFFICULTY_RANK.get(exercise_difficulty, 1)
    if level == "beginner":
        return ex_rank <= 1
    if level == "advanced":
        return True
    return ex_rank <= 2


def _score_exercise(
    exercise: dict[str, Any],
    target_slugs: set[str],
    focus_tags: set[str],
    *,
    gym_environment: bool,
) -> tuple[int, int, int, str]:
    primary = set(exercise.get("primary_muscles") or [])
    overlap = len(primary & target_slugs)
    tag_overlap = len(set(exercise.get("tags") or []) & focus_tags)
    if "hyrox" in focus_tags:
        name_lower = (exercise.get("name") or "").lower()
        if "hyrox" in (exercise.get("tags") or []):
            tag_overlap += 4
        if any(token in name_lower for token in ("sled", "ski", "burpee", "farmer", "wall ball", "sandbag", "row")):
            tag_overlap += 2
    mechanics_rank = 0 if (exercise.get("mechanics") or "") == "compound" else 1
    equipment = set(exercise.get("equipment_tokens") or [])
    gym_bonus = 0
    if gym_environment:
        if "barbell" in equipment or "machines" in equipment or "cable machine" in equipment:
            gym_bonus = 2
        if equipment == {"bodyweight"}:
            gym_bonus = -1
    return (overlap + tag_overlap * 2 + gym_bonus, -mechanics_rank, gym_bonus, exercise.get("name") or "")


def select_for_session(
    config: WorkoutGenerationConfig,
    session: ScheduleDay,
    catalog: list[dict[str, Any]],
    *,
    used_names: set[str],
) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    from app.services.equipment import GYM_ASSUMED_EQUIPMENT

    if config.environment.lower() == "gym" and not config.equipment:
        available = set(GYM_ASSUMED_EQUIPMENT)
    else:
        available = set(normalize_equipment(config.environment, config.equipment or None))

    target_slugs = set(expand_muscles(session.muscles))
    focus_tags = set(session.focus_tags)
    per_muscle = (
        BEGINNER_EXERCISES_PER_MUSCLE
        if config.fitness_level == "beginner"
        else DEFAULT_EXERCISES_PER_MUSCLE
    )
    cap = max_exercises_for_session(config)

    candidates: list[dict[str, Any]] = []
    for exercise in catalog:
        if not _difficulty_ok(config.fitness_level, exercise.get("difficulty") or "intermediate"):
            continue
        if not equipment_tokens_satisfied(exercise.get("equipment_tokens") or ["bodyweight"], available):
            continue
        primary = set(exercise.get("primary_muscles") or [])
        tags = set(exercise.get("tags") or [])
        if target_slugs and not (primary & target_slugs):
            if focus_tags and not (tags & focus_tags):
                continue
        elif focus_tags and target_slugs and not (tags & focus_tags):
            pass
        elif focus_tags and not target_slugs and not (tags & focus_tags):
            continue
        candidates.append(exercise)

    gym_environment = config.environment.lower() == "gym"
    candidates.sort(
        key=lambda ex: _score_exercise(
            ex,
            target_slugs,
            focus_tags,
            gym_environment=gym_environment,
        ),
        reverse=True,
    )

    picked: list[dict[str, Any]] = []
    muscle_counts: dict[str, int] = {m: 0 for m in session.muscles}

    def _materialize(exercise: dict[str, Any]) -> dict[str, Any]:
        sets, reps, rest = prescribe_sets_reps(config, exercise)
        return {
            "name": exercise["name"],
            "sets": sets,
            "reps": reps,
            "rest_sec": rest,
            "exercise_id": exercise.get("id"),
            "primary_muscles": list(exercise.get("primary_muscles") or []),
            "equipment_tokens": list(exercise.get("equipment_tokens") or []),
        }

    for muscle in session.muscles:
        slug_targets = set(expand_muscles([muscle]))
        for exercise in candidates:
            if len(picked) >= cap:
                break
            if exercise["name"] in used_names:
                continue
            primary = set(exercise.get("primary_muscles") or [])
            if not (primary & slug_targets):
                continue
            if muscle_counts.get(muscle, 0) >= per_muscle:
                continue
            picked.append(_materialize(exercise))
            used_names.add(exercise["name"])
            muscle_counts[muscle] = muscle_counts.get(muscle, 0) + 1

    if focus_tags and len(picked) < cap:
        for exercise in candidates:
            if len(picked) >= cap:
                break
            if exercise["name"] in used_names:
                continue
            if not (set(exercise.get("tags") or []) & focus_tags):
                continue
            picked.append(_materialize(exercise))
            used_names.add(exercise["name"])

    for muscle in session.muscles:
        if muscle_counts.get(muscle, 0) == 0:
            warnings.append(
                f"No catalog exercise found for muscle group '{muscle}' with current equipment."
            )

    if len(picked) < 2:
        warnings.append(
            f"Session '{session.label or session.day}' has insufficient exercises after equipment filtering."
        )

    return picked, warnings