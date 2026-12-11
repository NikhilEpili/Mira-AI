from __future__ import annotations

from typing import Any

from app.schemas.workout_generation import SubstituteExerciseResponse, WorkoutGenerationConfig
from app.services.workout_engine.selector import expand_muscles, select_for_session
from app.schemas.workout_generation import ScheduleDay, SessionExerciseOut
from app.services.workout_engine.catalog import get_catalog_sync
from app.services.workout_engine.volume import prescribe_sets_reps


def substitute_exercise(
    config: WorkoutGenerationConfig,
    exercise_name: str,
    *,
    session_muscles: list[str] | None = None,
    catalog: list[dict[str, Any]] | None = None,
    exclude_names: set[str] | None = None,
) -> SubstituteExerciseResponse:
    pool = catalog if catalog is not None else get_catalog_sync()
    exclude = set(exclude_names or [])
    exclude.add(exercise_name)

    original = next((ex for ex in pool if ex["name"].lower() == exercise_name.lower()), None)
    muscles = session_muscles or list(original.get("primary_muscles") or []) if original else []

    session = ScheduleDay(
        day="Substitute",
        label="Substitution",
        muscles=muscles or ["chest"],
    )
    picked, warnings = select_for_session(
        config,
        session,
        pool,
        used_names=exclude,
    )

    if not picked and original:
        slug_targets = set(expand_muscles(muscles))
        for exercise in pool:
            if exercise["name"] in exclude:
                continue
            primary = set(exercise.get("primary_muscles") or [])
            if slug_targets and not (primary & slug_targets):
                continue
            sets, reps, rest = prescribe_sets_reps(config, exercise)
            picked = [
                {
                    "name": exercise["name"],
                    "sets": sets,
                    "reps": reps,
                    "rest_sec": rest,
                    "exercise_id": exercise.get("id"),
                    "primary_muscles": list(exercise.get("primary_muscles") or []),
                    "equipment_tokens": list(exercise.get("equipment_tokens") or []),
                }
            ]
            break

    if not picked:
        return SubstituteExerciseResponse(
            original=exercise_name,
            substitute=SessionExerciseOut(
                name=exercise_name,
                sets=3,
                reps="10",
                rest_sec=60,
            ),
            warnings=["No suitable substitute found with available equipment."],
        )

    sub = picked[0]
    return SubstituteExerciseResponse(
        original=exercise_name,
        substitute=SessionExerciseOut.model_validate(sub),
        warnings=warnings,
    )