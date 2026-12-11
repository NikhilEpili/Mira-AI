from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


def _connect_args(database_url: str) -> dict:
    if "asyncpg" in database_url:
        return {"ssl": True}
    return {}


engine = create_async_engine(
    settings.async_database_url,
    echo=settings.debug,
    connect_args=_connect_args(settings.async_database_url),
)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session