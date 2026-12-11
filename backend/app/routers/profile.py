from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.deps import get_current_user
from app.models.fitness import FitnessProfile
from app.models.user import User
from app.schemas.profile import FitnessProfileResponse, FitnessProfileUpsert
from app.services.equipment import normalize_equipment

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=FitnessProfileResponse | None)
async def get_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FitnessProfile | None:
    result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == user.id))
    return result.scalar_one_or_none()


@router.put("", response_model=FitnessProfileResponse)
async def upsert_profile(
    body: FitnessProfileUpsert,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FitnessProfile:
    result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == user.id))
    profile = result.scalar_one_or_none()
    if profile is None:
        profile = FitnessProfile(user_id=user.id)
        db.add(profile)

    data = body.model_dump()
    data["equipment_available"] = normalize_equipment(
        data["training_environment"],
        data.get("equipment_available"),
    )
    for field, value in data.items():
        setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)
    return profile