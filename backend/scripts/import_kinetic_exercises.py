"""Build backend/data/exercises_catalog.json from kinetic-place/exercises-db (en)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUT_PATH = DATA_DIR / "exercises_catalog.json"
HYROX_PATH = DATA_DIR / "hyrox_extensions.json"

# Kinetic equipment name / family -> Mira equipment tokens (all must be satisfied per exercise).
_EQUIPMENT_MAP: list[tuple[str, str]] = [
    ("body weight", "bodyweight"),
    ("bodyweight", "bodyweight"),
    ("barbell", "barbell"),
    ("dumbbell", "dumbbells"),
    ("kettlebell", "kettlebell"),
    ("cable", "cable machine"),
    ("machine", "machines"),
    ("smith", "machines"),
    ("bench", "bench"),
    ("rack", "rack"),
    ("pull-up", "pull-up bar"),
    ("pull up", "pull-up bar"),
    ("chin-up", "pull-up bar"),
    ("treadmill", "treadmill"),
    ("rower", "rowing machine"),
    ("rowing machine", "rowing machine"),
    ("bike", "bike"),
    ("elliptical", "machines"),
    ("stair", "machines"),
    ("sled", "sled"),
    ("sandbag", "sandbag"),
    ("wall ball", "wall_ball"),
    ("medicine ball", "wall_ball"),
    ("resistance band", "resistance_bands"),
    ("band", "resistance_bands"),
    ("yoga mat", "yoga_mat"),
    ("box", "box"),
    ("battle rope", "battle_ropes"),
    ("ski", "ski_erg"),
    ("ski-erg", "ski_erg"),
    ("ez bar", "barbell"),
    ("trap bar", "barbell"),
    ("landmine", "barbell"),
]


def _tokenize_equipment(equipment: list[dict]) -> list[str]:
    tokens: list[str] = []
    seen: set[str] = set()
    for item in equipment:
        blob = f"{item.get('name', '')} {item.get('family', '')}".lower()
        matched = False
        for needle, token in _EQUIPMENT_MAP:
            if needle in blob:
                if token not in seen:
                    tokens.append(token)
                    seen.add(token)
                matched = True
        if not matched and blob.strip():
            if "other" in blob or "none" in blob:
                if "bodyweight" not in seen:
                    tokens.append("bodyweight")
                    seen.add("bodyweight")
    if not tokens:
        tokens.append("bodyweight")
    return tokens


def _muscles(muscle_groups: list[dict], muscle_type: str) -> list[str]:
    return [
        mg["slug"]
        for mg in muscle_groups
        if mg.get("type") == muscle_type and mg.get("slug")
    ]


def _normalize_kinetic_record(raw: dict) -> dict | None:
    name = (raw.get("name") or "").strip()
    if not name:
        return None
    primary = _muscles(raw.get("muscleGroups") or [], "primary")
    secondary = _muscles(raw.get("muscleGroups") or [], "secondary")
    if not primary:
        return None
    return {
        "external_id": raw.get("id"),
        "name": name,
        "slug": raw.get("slug") or name.lower().replace(" ", "-"),
        "primary_muscles": primary,
        "secondary_muscles": secondary,
        "equipment_tokens": _tokenize_equipment(raw.get("equipment") or []),
        "difficulty": (raw.get("difficultyLevel") or "intermediate").lower(),
        "mechanics": (raw.get("mechanics") or "compound").lower(),
        "force_type": (raw.get("forceType") or "push").lower(),
        "category": (raw.get("category") or "strength").lower(),
        "tags": [],
        "source": "kinetic",
    }


def _load_hyrox_extensions() -> list[dict]:
    if HYROX_PATH.is_file():
        return json.loads(HYROX_PATH.read_text(encoding="utf-8"))
    return []


def main() -> int:
    kinetic_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if kinetic_path is None:
        print("Usage: python import_kinetic_exercises.py <path-to-en/exercises.json>", file=sys.stderr)
        return 1
    raw_list = json.loads(kinetic_path.read_text(encoding="utf-8"))
    catalog: list[dict] = []
    seen_names: set[str] = set()
    for raw in raw_list:
        row = _normalize_kinetic_record(raw)
        if row is None:
            continue
        key = row["name"].lower()
        if key in seen_names:
            continue
        seen_names.add(key)
        catalog.append(row)
    for row in _load_hyrox_extensions():
        key = row["name"].lower()
        if key not in seen_names:
            seen_names.add(key)
            catalog.append(row)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(catalog)} exercises to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())