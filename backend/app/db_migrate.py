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
_USER_SECURITY_COLUMNS_SQLITE = [
    "ALTER TABLE users ADD COLUMN invite_code VARCHAR(32)",
    "ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN llm_data_consent_at DATETIME",
]
_USER_SECURITY_COLUMNS_POSTGRES = [
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS invite_code VARCHAR(32)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS llm_data_consent_at TIMESTAMPTZ",
]


async def apply_schema_patches(engine: AsyncEngine) -> None:
    url = str(engine.url)
    async with engine.begin() as conn:
        if "sqlite" in url:
            for stmt in _SQLITE_PLAN_COLUMNS + _SQLITE_SESSION_COLUMNS + _USER_SECURITY_COLUMNS_SQLITE:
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
        else:
            for stmt in _USER_SECURITY_COLUMNS_POSTGRES:
                await conn.execute(text(stmt))
        await conn.execute(
            text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_invite_code ON users(invite_code)")
        )


async def apply_sqlite_patches(engine: AsyncEngine) -> None:
    await apply_schema_patches(engine)
