from app.services.routine_progress import detect_anomalies, exercises_log_from_prescription, normalize_exercise_logs

PRESCRIPTION = [
    {"name": "Barbell Bench Press", "sets": 4, "reps": "8-10", "rest_sec": 90},
    {"name": "Upright Row", "sets": 4, "reps": "8-10", "rest_sec": 90},
]


def test_prescription_seed_creates_sets():
    seeded = exercises_log_from_prescription(PRESCRIPTION)
    assert len(seeded) == 2
    assert len(seeded[0]["sets_performed"]) == 4


def test_anomaly_flags_substitution_and_sets_deviation():
    payload = [
        {
            "name": "Dumbbell Bench Press",
            "prescription_sets": 4,
            "sets_performed": [{"reps": 8, "weight_kg": 50, "completed": True}],
        }
    ]
    normalized = normalize_exercise_logs(payload, PRESCRIPTION)
    flags = detect_anomalies(normalized, PRESCRIPTION)
    assert "exercise_substitution" in flags
    assert any(f.startswith("sets_deviation:") for f in flags)


def test_anomaly_weight_out_of_range():
    payload = [
        {
            "name": "Barbell Bench Press",
            "prescription_sets": 4,
            "sets_performed": [{"reps": 8, "weight_kg": 999, "completed": True}],
        }
    ]
    normalized = normalize_exercise_logs(payload, PRESCRIPTION)
    flags = detect_anomalies(normalized, PRESCRIPTION)
    assert any(f.startswith("weight_out_of_range:") for f in flags)