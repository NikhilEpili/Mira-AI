from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fitness import WorkoutModificationRequest
from app.models.user import User

REQUEST_MISSED = "missed_workout"
REQUEST_SCHEDULE = "schedule_adjustment"
REQUEST_TEMPORARY = "temporary_substitution"
REQUEST_PERMANENT = "permanent"
REQUEST_WORKOUT_CHANGE = "workout_change"
REQUEST_NUTRITION_CHANGE = "nutrition_change"
REQUEST_EQUIPMENT = "equipment_mismatch"


async def notify_trainer(
    db: AsyncSession,
    client: User,
    *,
    request_type: str,
    description: str,
    session_id: int | None = None,
    proposed_changes: dict[str, Any] | None = None,
) -> WorkoutModificationRequest | None:
    if client.trainer_id is None:
        return None
    mod = WorkoutModificationRequest(
        client_id=client.id,
        trainer_id=client.trainer_id,
        session_id=session_id,
        request_type=request_type,
        description=description.strip()[:2000],
        proposed_changes=proposed_changes,
        status="pending",
    )
    db.add(mod)
    await db.flush()
    return mod