from datetime import UTC, date, datetime
from typing import Any

from app.models.fitness import RoutineProgressLog, WorkoutSession

MAX_SETS_PER_EXERCISE = 20
ANOMALY_SETS_DELTA_THRESHOLD = 2
ANOMALY_WEIGHT_KG_MAX = 400


def exercises_log_from_prescription(exercises: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for ex in exercises:
        prescribed_sets = int(ex.get("sets", 3))
        rows.append(
            {
                "name": str(ex.get("name", "Exercise")),
                "prescription_sets": prescribed_sets,
                "prescription_reps": str(ex.get("reps", "")),
                "prescription_rest_sec": int(ex.get("rest_sec", 60)),
                "sets_performed": [
                    {"reps": None, "weight_kg": None, "completed": False} for _ in range(prescribed_sets)
                ],
            }
        )
    return rows


def normalize_exercise_logs(
    payload: list[dict[str, Any]],
    prescription: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    prescription_by_name = {str(ex.get("name", "")).lower(): ex for ex in (prescription or [])}
    normalized: list[dict[str, Any]] = []
    for item in payload:
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        presc = prescription_by_name.get(name.lower())
        presc_sets = int(item.get("prescription_sets") or (presc.get("sets") if presc else 0) or 0)
        presc_reps = item.get("prescription_reps") or (presc.get("reps") if presc else None)
        presc_rest = item.get("prescription_rest_sec") or (presc.get("rest_sec") if presc else None)

        sets_raw = item.get("sets_performed") or []
        sets_performed: list[dict[str, Any]] = []
        for row in list(sets_raw)[:MAX_SETS_PER_EXERCISE]:
            reps = row.get("reps")
            weight = row.get("weight_kg")
            completed = bool(row.get("completed", True))
            sets_performed.append(
                {
                    "reps": int(reps) if reps is not None and reps != "" else None,
                    "weight_kg": float(weight) if weight is not None and weight != "" else None,
                    "completed": completed,
                }
            )
        if not sets_performed and presc_sets > 0:
            sets_performed = [
                {"reps": None, "weight_kg": None, "completed": False} for _ in range(min(presc_sets, MAX_SETS_PER_EXERCISE))
            ]

        normalized.append(
            {
                "name": name,
                "prescription_sets": presc_sets or None,
                "prescription_reps": str(presc_reps) if presc_reps is not None else None,
                "prescription_rest_sec": int(presc_rest) if presc_rest is not None else None,
                "sets_performed": sets_performed,
            }
        )
    if not normalized:
        raise ValueError("At least one exercise is required")
    return normalized


def detect_anomalies(
    exercises: list[dict[str, Any]],
    prescription: list[dict[str, Any]],
) -> list[str]:
    flags: list[str] = []
    presc_names = {str(ex.get("name", "")).lower() for ex in prescription}
    logged_names = {str(ex.get("name", "")).lower() for ex in exercises}

    substitutions = logged_names - presc_names
    if substitutions:
        flags.append("exercise_substitution")

    for ex in exercises:
        name = str(ex.get("name", "Exercise"))
        prescribed_sets = ex.get("prescription_sets")
        performed = ex.get("sets_performed") or []
        completed_sets = [s for s in performed if s.get("completed")]
        if prescribed_sets and abs(len(completed_sets) - int(prescribed_sets)) >= ANOMALY_SETS_DELTA_THRESHOLD:
            flags.append(f"sets_deviation:{name}")

        if performed and not completed_sets:
            flags.append(f"no_completed_sets:{name}")

        for idx, s in enumerate(performed, start=1):
            reps = s.get("reps")
            weight = s.get("weight_kg")
            if reps is not None and (reps < 0 or reps > 100):
                flags.append(f"reps_out_of_range:{name}:set{idx}")
            if weight is not None and (weight < 0 or weight > ANOMALY_WEIGHT_KG_MAX):
                flags.append(f"weight_out_of_range:{name}:set{idx}")

    return sorted(set(flags))


def serialize_log(
    log: RoutineProgressLog,
    session: WorkoutSession,
) -> dict[str, Any]:
    return {
        "id": log.id,
        "session_id": log.session_id,
        "plan_id": log.plan_id,
        "performed_on": log.performed_on,
        "day_label": session.day_label,
        "scheduled_on": session.scheduled_on,
        "session_status": session.status,
        "exercises": log.exercises,
        "client_notes": log.client_notes,
        "anomaly_flags": log.anomaly_flags or [],
        "revision": log.revision,
        "created_at": log.created_at,
        "updated_at": log.updated_at,
    }


def touch_log(
    log: RoutineProgressLog,
    *,
    performed_on: date,
    exercises: list[dict[str, Any]],
    anomalies: list[str],
    client_notes: str | None,
) -> None:
    log.performed_on = performed_on
    log.exercises = exercises
    log.anomaly_flags = anomalies
    log.client_notes = client_notes
    log.revision += 1
    log.updated_at = datetime.now(UTC)