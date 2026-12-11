import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

_SQLITE_PLAN_COLUMNS = [
    "ALTER TABLE workout_plans ADD COLUMN is_published BOOLEAN NOT NULL DEFAULT 0",
    "ALTER TABLE workout_plans ADD COLUMN published_at DATETIME",
]
_SQLITE_SESSION_COLUMNS = [
    "ALTER TABLE workout_sessions ADD COLUMN scheduled_on DATE",
]


async def apply_sqlite_patches(engine: AsyncEngine) -> None:
    if "sqlite" not in str(engine.url):
        return
    async with engine.begin() as conn:
        for stmt in _SQLITE_PLAN_COLUMNS + _SQLITE_SESSION_COLUMNS:
            try:
                await conn.execute(text(stmt))
            except Exception:
                pass
        try:
            await conn.execute(text("ALTER TABLE users ADD COLUMN public_id VARCHAR(36)"))
        except Exception:
            pass
        missing = await conn.execute(text("SELECT id FROM users WHERE public_id IS NULL"))
        for row in missing.fetchall():
            await conn.execute(
                text("UPDATE users SET public_id = :public_id WHERE id = :id"),
                {"public_id": str(uuid.uuid4()), "id": row[0]},
            )
        await conn.execute(
            text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_public_id ON users(public_id)")
        )
        await conn.execute(
            text(
                "UPDATE workout_plans SET is_published = 1 WHERE is_active = 1 AND is_published = 0"
            )
        )