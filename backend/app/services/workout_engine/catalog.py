from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.exercise import Exercise

_DATA_PATH = Path(__file__).resolve().parents[3] / "data" / "exercises_catalog.json"
_catalog_cache: list[dict[str, Any]] | None = None


def _load_json_catalog() -> list[dict[str, Any]]:
    global _catalog_cache
    if _catalog_cache is not None:
        return _catalog_cache
    if not _DATA_PATH.is_file():
        _catalog_cache = []
        return _catalog_cache
    rows = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    for index, row in enumerate(rows):
        row.setdefault("id", index + 1)
    _catalog_cache = rows
    return _catalog_cache


def get_catalog_sync() -> list[dict[str, Any]]:
    return list(_load_json_catalog())


def invalidate_catalog_cache() -> None:
    global _catalog_cache
    _catalog_cache = None


def exercise_record_to_dict(exercise: Exercise) -> dict[str, Any]:
    return {
        "id": exercise.id,
        "external_id": exercise.external_id,
        "name": exercise.name,
        "slug": exercise.slug,
        "primary_muscles": list(exercise.primary_muscles or []),
        "secondary_muscles": list(exercise.secondary_muscles or []),
        "equipment_tokens": list(exercise.equipment_tokens or []),
        "difficulty": exercise.difficulty,
        "mechanics": exercise.mechanics,
        "force_type": exercise.force_type,
        "category": exercise.category,
        "tags": list(exercise.tags or []),
        "source": exercise.source,
    }


async def load_catalog_from_db(db: AsyncSession) -> list[dict[str, Any]]:
    result = await db.execute(select(Exercise).order_by(Exercise.name.asc()))
    rows = [exercise_record_to_dict(row) for row in result.scalars().all()]
    return rows if rows else get_catalog_sync()


async def ensure_exercises_seeded(db: AsyncSession) -> int:
    existing = await db.execute(select(Exercise.id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return 0
    catalog = get_catalog_sync()
    for row in catalog:
        db.add(
            Exercise(
                external_id=row.get("external_id"),
                name=row["name"],
                slug=row.get("slug") or row["name"].lower().replace(" ", "-"),
                primary_muscles=row.get("primary_muscles") or [],
                secondary_muscles=row.get("secondary_muscles") or [],
                equipment_tokens=row.get("equipment_tokens") or ["bodyweight"],
                difficulty=row.get("difficulty") or "intermediate",
                mechanics=row.get("mechanics") or "compound",
                force_type=row.get("force_type") or "push",
                category=row.get("category") or "strength",
                tags=row.get("tags") or [],
                source=row.get("source") or "kinetic",
            )
        )
    await db.flush()
    return len(catalog)