import os
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_TEST_DB = ROOT / "tests" / "_pytest.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB.as_posix()}"
os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-characters")
os.environ.setdefault("CHAT_ENCRYPTION_KEY", "test-chat-encryption-key-32-characters!!")
os.environ.setdefault("SEED_DEMO_DATA", "false")
os.environ.setdefault("ALLOW_TRAINER_REGISTRATION", "true")
os.environ.setdefault("AUTH_RATE_LIMIT_PER_MINUTE", "1000")
os.environ.setdefault("CHAT_RATE_LIMIT_PER_MINUTE", "1000")


@pytest.fixture(autouse=True)
async def _reset_rate_limiter() -> AsyncIterator[None]:
    from app.middleware import rate_limit as rate_limit_mod

    rate_limit_mod.limiter = rate_limit_mod.SlidingWindowLimiter()
    yield
    await rate_limit_mod.limiter.reset()


@pytest.fixture(scope="session", autouse=True)
async def _run_app_lifespan() -> AsyncIterator[None]:
    from app.main import app

    async with app.router.lifespan_context(app):
        yield


@pytest.fixture
async def api_client() -> AsyncIterator[AsyncClient]:
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def register_user(
    client: AsyncClient,
    *,
    email: str,
    password: str,
    role: str,
    display_name: str = "Test User",
    trainer_email: str | None = None,
    invite_code: str | None = None,
) -> dict:
    body: dict = {
        "email": email,
        "password": password,
        "display_name": display_name,
        "role": role,
    }
    if role == "client":
        body["trainer_email"] = trainer_email
        body["invite_code"] = invite_code
    response = await client.post("/api/v1/auth/register", json=body)
    assert response.status_code == 201, response.text
    return response.json()