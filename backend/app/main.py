import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import AsyncSessionLocal, Base, engine
from app.db_migrate import apply_sqlite_patches
from app.routers import auth, chat, client, coach, profile, progress, routine_progress, trainer, workouts
from app.seed import seed_catalog_and_templates, seed_demo_users


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await apply_sqlite_patches(engine)
    async with AsyncSessionLocal() as session:
        await seed_catalog_and_templates(session)
        if settings.seed_demo_data:
            await seed_demo_users(session)
        await session.commit()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
    llm_status = "configured" if settings.llm_configured else "demo"
    backends: list[str] = []
    if settings.has_gemini:
        backends.append("gemini")
    if settings.has_openai_compatible:
        backends.append("openai_compatible")
    return {
        "status": "ok",
        "service": "mira-api",
        "llm": llm_status,
        "ai_provider": settings.ai_provider,
        "llm_backends": ",".join(backends) if backends else "demo_only",
        "git_commit": os.environ.get("RENDER_GIT_COMMIT", "local"),
        "release": "chat-markdown-session-tweak-v1",
    }