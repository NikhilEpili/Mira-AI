import pytest
from httpx import AsyncClient

from app.config import settings
from tests.conftest import register_user

pytestmark = pytest.mark.asyncio


async def test_trainer_registration_closed(api_client: AsyncClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "allow_trainer_registration", False)
    response = await api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "closed-trainer@example.com",
            "password": "TrainerPass1",
            "display_name": "Coach",
            "role": "trainer",
        },
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "trainer_registration_closed"


async def test_refresh_requires_csrf(api_client: AsyncClient):
    await register_user(
        api_client,
        email="csrf-user@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="Coach",
    )
    response = await api_client.post("/api/v1/auth/refresh")
    assert response.status_code == 403


async def test_refresh_with_csrf_succeeds(api_client: AsyncClient):
    await register_user(
        api_client,
        email="refresh-user@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="Coach",
    )
    login = await api_client.post(
        "/api/v1/auth/login",
        json={"email": "refresh-user@example.com", "password": "TrainerPass1"},
    )
    assert login.status_code == 200
    csrf = login.json()["csrf_token"]
    refreshed = await api_client.post("/api/v1/auth/refresh", headers={"X-Mira-CSRF": csrf})
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()
    assert "csrf_token" in refreshed.json()


async def test_must_change_password_blocks_client_api(api_client: AsyncClient):
    trainer_session = await register_user(
        api_client,
        email="owner@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="Owner",
    )
    trainer_headers = {"Authorization": f"Bearer {trainer_session['access_token']}"}
    me = await api_client.get("/api/v1/auth/me", headers=trainer_headers)
    invite_code = me.json()["invite_code"]

    create_client = await api_client.post(
        "/api/v1/trainer/clients",
        headers=trainer_headers,
        json={
            "email": "temp-client@example.com",
            "display_name": "Athlete",
            "password": "TempPass1234",
        },
    )
    assert create_client.status_code == 201, create_client.text

    login = await api_client.post(
        "/api/v1/auth/login",
        json={"email": "temp-client@example.com", "password": "TempPass1234"},
    )
    assert login.status_code == 200
    body = login.json()
    assert body["must_change_password"] is True
    client_headers = {"Authorization": f"Bearer {body['access_token']}"}

    blocked = await api_client.get("/api/v1/client/dashboard", headers=client_headers)
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "password_change_required"

    csrf = body["csrf_token"]
    changed = await api_client.post(
        "/api/v1/auth/change-password",
        headers={**client_headers, "X-Mira-CSRF": csrf},
        json={"current_password": "TempPass1234", "new_password": "NewClientPass1"},
    )
    assert changed.status_code == 200, changed.text
    new_token = changed.json()["access_token"]
    allowed = await api_client.get(
        "/api/v1/client/dashboard",
        headers={"Authorization": f"Bearer {new_token}"},
    )
    assert allowed.status_code == 200


async def test_trainer_cannot_open_foreign_client(api_client: AsyncClient):
    owner = await register_user(
        api_client,
        email="trainer-a@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="A",
    )
    outsider = await register_user(
        api_client,
        email="trainer-b@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="B",
    )
    owner_me = await api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    )
    await register_user(
        api_client,
        email="client-x@example.com",
        password="ClientPass123",
        role="client",
        display_name="Client X",
        trainer_email="trainer-a@example.com",
        invite_code=owner_me.json()["invite_code"],
    )
    clients = await api_client.get(
        "/api/v1/trainer/clients",
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    )
    public_id = clients.json()[0]["public_id"]

    foreign = await api_client.get(
        f"/api/v1/trainer/clients/{public_id}",
        headers={"Authorization": f"Bearer {outsider['access_token']}"},
    )
    assert foreign.status_code == 404


async def test_unpublished_plan_session_not_completable(api_client: AsyncClient):
    from datetime import date

    from sqlalchemy import select

    from app.database import AsyncSessionLocal
    from app.models.fitness import WorkoutPlan, WorkoutSession
    from app.models.user import User

    trainer_session = await register_user(
        api_client,
        email="plan-trainer@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="Plan Coach",
    )
    trainer_headers = {"Authorization": f"Bearer {trainer_session['access_token']}"}
    me = await api_client.get("/api/v1/auth/me", headers=trainer_headers)
    invite = me.json()["invite_code"]

    client_session = await register_user(
        api_client,
        email="plan-client@example.com",
        password="ClientPass123",
        role="client",
        display_name="Plan Client",
        trainer_email="plan-trainer@example.com",
        invite_code=invite,
    )
    client_headers = {"Authorization": f"Bearer {client_session['access_token']}"}

    async with AsyncSessionLocal() as db:
        client_row = await db.execute(select(User).where(User.email == "plan-client@example.com"))
        client = client_row.scalar_one()
        plan = WorkoutPlan(
            user_id=client.id,
            title="Draft",
            description=None,
            focus="strength",
            duration_weeks=4,
            schedule={},
            is_active=True,
            is_published=False,
        )
        db.add(plan)
        await db.flush()
        session = WorkoutSession(
            plan_id=plan.id,
            day_label="Day 1",
            scheduled_on=date.today(),
            exercises=[],
            status="pending",
        )
        db.add(session)
        await db.commit()
        session_id = session.id

    complete = await api_client.post(
        f"/api/v1/workouts/sessions/{session_id}/complete",
        headers=client_headers,
        json={"notes": None},
    )
    assert complete.status_code == 404


async def test_refresh_rotates_and_invalidates_prior_refresh(api_client: AsyncClient):
    session = await register_user(
        api_client,
        email="rotate@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="Rotate",
    )
    old_csrf = session["csrf_token"]
    old_refresh = api_client.cookies.get("mira_refresh")
    assert old_refresh

    refreshed = await api_client.post("/api/v1/auth/refresh", headers={"X-Mira-CSRF": old_csrf})
    assert refreshed.status_code == 200

    stale = await api_client.post(
        "/api/v1/auth/refresh",
        headers={"X-Mira-CSRF": old_csrf},
        cookies={"mira_refresh": old_refresh},
    )
    assert stale.status_code == 401


async def test_logout_invalidates_refresh_token(api_client: AsyncClient):
    session = await register_user(
        api_client,
        email="logout@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="Logout",
    )
    csrf = session["csrf_token"]
    refresh_value = api_client.cookies.get("mira_refresh")
    assert refresh_value

    logout = await api_client.post("/api/v1/auth/logout", headers={"X-Mira-CSRF": csrf})
    assert logout.status_code == 204

    again = await api_client.post(
        "/api/v1/auth/refresh",
        headers={"X-Mira-CSRF": csrf},
        cookies={"mira_refresh": refresh_value},
    )
    assert again.status_code == 401


async def test_llm_consent_required_for_chat_history(api_client: AsyncClient):
    trainer_session = await register_user(
        api_client,
        email="consent-trainer@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="Consent Coach",
    )
    trainer_headers = {"Authorization": f"Bearer {trainer_session['access_token']}"}
    me = await api_client.get("/api/v1/auth/me", headers=trainer_headers)
    invite = me.json()["invite_code"]

    client_session = await register_user(
        api_client,
        email="consent-client@example.com",
        password="ClientPass123",
        role="client",
        display_name="Consent Client",
        trainer_email="consent-trainer@example.com",
        invite_code=invite,
    )
    client_headers = {"Authorization": f"Bearer {client_session['access_token']}"}

    profile = await api_client.put("/api/v1/profile", headers=client_headers, json={})
    assert profile.status_code == 200

    blocked = await api_client.get("/api/v1/coach/history", headers=client_headers)
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "llm_consent_required"

    accepted = await api_client.post("/api/v1/client/llm-consent", headers=client_headers)
    assert accepted.status_code == 200

    history = await api_client.get("/api/v1/coach/history", headers=client_headers)
    assert history.status_code == 200


async def test_invite_code_rotation_invalidates_old_code(api_client: AsyncClient):
    trainer_session = await register_user(
        api_client,
        email="invite-trainer@example.com",
        password="TrainerPass1",
        role="trainer",
        display_name="Invite Coach",
    )
    trainer_headers = {"Authorization": f"Bearer {trainer_session['access_token']}"}
    me = await api_client.get("/api/v1/auth/me", headers=trainer_headers)
    old_invite = me.json()["invite_code"]

    rotated = await api_client.post("/api/v1/trainer/invite-code/rotate", headers=trainer_headers)
    assert rotated.status_code == 200
    new_invite = rotated.json()["invite_code"]
    assert new_invite != old_invite

    stale_client = await api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "stale-invite@example.com",
            "password": "ClientPass123",
            "display_name": "Stale",
            "role": "client",
            "trainer_email": "invite-trainer@example.com",
            "invite_code": old_invite,
        },
    )
    assert stale_client.status_code == 400

    fresh_client = await api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "fresh-invite@example.com",
            "password": "ClientPass123",
            "display_name": "Fresh",
            "role": "client",
            "trainer_email": "invite-trainer@example.com",
            "invite_code": new_invite,
        },
    )
    assert fresh_client.status_code == 201