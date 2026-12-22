from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


async def rotate_user_tokens(db: AsyncSession, user: User) -> User:
    user.token_version += 1
    await db.commit()
    await db.refresh(user)
    return user