import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.config import settings, validate_runtime_settings
from app.database import AsyncSessionLocal, Base, engine
from app.db_migrate import apply_schema_patches
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.models.user import ROLE_TRAINER, User
from app.routers import auth, chat, client, coach, profile, progress, routine_progress, trainer, workouts
from app.security import new_invite_code
from app.seed import seed_catalog_and_templates, seed_demo_users


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_runtime_settings(settings)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await apply_schema_patches(engine)
    async with AsyncSessionLocal() as session:
        await seed_catalog_and_templates(session)
        if settings.seed_demo_data and not settings.is_production:
            await seed_demo_users(session)
        missing_invites = await session.execute(
            select(User).where(User.role == ROLE_TRAINER, User.invite_code.is_(None))
        )
        for trainer in missing_invites.scalars().all():
            trainer.invite_code = new_invite_code()
        await session.commit()
    yield


app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Mira-CSRF"],
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(trainer.router, prefix="/api/v1")
app.include_router(client.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(profile.router, prefix="/api/v1")
app.include_router(coach.router, prefix="/api/v1")
app.include_router(workouts.router, prefix="/api/v1")
app.include_router(progress.router, prefix="/api/v1")
app.include_router(routine_progress.router, prefix="/api/v1")


@app.get("/health")
async def health() -> dict[str, str]:
    payload = {
        "status": "ok",
        "service": "mira-api",
    }
    if not settings.is_production:
        payload["llm"] = "configured" if settings.llm_configured else "demo"
        payload["git_commit"] = os.environ.get("RENDER_GIT_COMMIT", "local")
    return payload
