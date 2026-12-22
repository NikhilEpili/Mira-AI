# MIRA codebase context for reviewers

This document describes how the application is structured and which security controls are implemented in code. Verify claims against the cited files; do not treat this file as a substitute for reading the source.

## What the product is

MIRA is a trainer/client fitness platform:

- Trainers register, receive an invite code, create or invite clients, draft workout plans, and publish them.
- Clients complete onboarding, follow **published** plans, log progress, and chat with Mira.
- Mira is a FastAPI service that calls an LLM (or a rule-based fallback) and stores chat history per client.

Stack: Next.js frontend, FastAPI backend, SQLAlchemy async, SQLite in local development, Postgres in production.

## Request path

1. Browser calls `frontend/src/lib/api.ts`.
2. Access token is held in memory (`frontend/src/lib/auth-storage.ts`).
3. Refresh token is an HttpOnly cookie scoped to `/api/v1/auth` (`backend/app/auth_cookies.py`).
4. FastAPI routers live under `/api/v1` (`backend/app/main.py`).
5. Auth dependencies are in `backend/app/deps.py`.

## Security controls (implemented)

### Authentication and sessions

- Passwords hashed with bcrypt (`backend/app/security.py`).
- Password policy: 10–128 characters, at least one letter and one number.
- Login password length is capped to limit bcrypt CPU abuse (`backend/app/schemas/auth.py`).
- Access JWTs expire in 30 minutes; refresh JWTs live in an HttpOnly cookie.
- JWTs include `typ` and `ver`. Refresh, logout, and password change increment `users.token_version`, invalidating older access and refresh JWTs (`backend/app/services/session_rotation.py`, `backend/app/routers/auth.py`).
- Cookie refresh/logout/change-password require header `X-Mira-CSRF` matching a per-session value embedded in the refresh JWT (`backend/app/routers/auth.py`, `backend/app/security.py`).
- Trainer self-registration can be disabled via `ALLOW_TRAINER_REGISTRATION` (default open in dev, closed in production unless set).
- Register returns a generic error instead of confirming that an email exists.
- Production startup fails if `SECRET_KEY` is missing, short, or a known placeholder (`backend/app/config.py`).

### Authorization

- Trainer routes require `role=trainer`.
- Client routes require `role=client`.
- Trainer access to a client uses `get_client_owned` (trainer_id + public_id).
- Chat history is filtered by `CoachMessage.user_id == current_user.id`.
- Clients can complete, skip, or log only sessions on **published** plans (`backend/app/routers/workouts.py`, `backend/app/routers/routine_progress.py`).
- Client self-registration requires trainer email **and** invite code (`backend/app/routers/auth.py`).
- Trainer-created clients get a trainer-chosen temporary password and `must_change_password=true`.
- `get_active_user` blocks API access until the password is changed (`backend/app/deps.py`, detail `password_change_required`).
- Chat requires recorded LLM consent (`users.llm_data_consent_at`, `POST /api/v1/client/llm-consent`). See `PRIVACY.md`.
- Trainers can rotate invite codes (`POST /api/v1/trainer/invite-code/rotate`).

### Chat confidentiality

- TLS is the transport protection. The API does **not** hand AES keys to the browser.
- Chat rows are stored with AES-256-GCM, per-user HKDF keys, random 96-bit nonces, and user-id AAD (`backend/app/services/message_crypto.py`).
- Production requires `CHAT_ENCRYPTION_KEY` and does not derive the chat key from `SECRET_KEY`.
- Legacy plaintext rows remain readable so existing databases can migrate; new writes are encrypted (`backend/app/services/coach_messages.py`).

### Abuse and content controls

- Sliding-window rate limits on login, register, refresh, change-password, and chat POST (`backend/app/middleware/rate_limit.py`).
- `X-Forwarded-For` is ignored unless `TRUST_PROXY_HEADERS=true`. When trusted, the last hop is used.
- Chat input guardrails: length, Unicode NFKC, crisis phrases, injection phrases, PII redaction (`backend/app/services/chat_guardrails.py`).
- Profile fields interpolated into the model prompt are length-capped and injection-filtered.
- Assistant output is scanned for prompt leakage and banned meal terms using **word boundaries**, so words like `hamstring` are not treated as `ham` (`backend/app/services/nutrition_policy.py`).
- Crisis messages receive a fixed safe reply and are not sent to the LLM.

### HTTP hardening

- CORS allowlist, credentialed requests, restricted methods/headers.
- Security headers including CSP, frame denial, and HSTS in production (`backend/app/middleware/security_headers.py`).
- Production disables `/docs`, `/redoc`, and `/openapi.json`.
- Production `/health` returns only status and service name.
- Production refuses `SEED_DEMO_DATA=true` and localhost CORS origins.
- Gemini API key is sent in the `x-goog-api-key` header, not the query string.
- Frontend CSP is set in `frontend/next.config.ts`. Markdown links are restricted to http(s), mailto, relative, and hash URLs.

## How to verify

From `backend/`:

```bash
python -m pytest tests -q
```

Relevant tests:

- `tests/test_message_crypto.py` — AES-GCM round trip, wrong-user decrypt, plaintext reject, tamper reject
- `tests/test_chat_guardrails.py` — crisis, injection, PII, hamstring false positive
- `tests/test_security_hardening.py` — password policy, production fail-closed settings, forwarded-for handling
- `tests/test_coach_messages.py` — encrypt at rest
- `tests/test_rate_limit.py` — sliding window
- `tests/test_api_security.py` — CSRF refresh, password-change gate, trainer IDOR, unpublished sessions

## Residual limits (honest)

These are architectural limits, not hidden bugs:

- The server must see chat plaintext to call the LLM. This is encryption **in transit (TLS)** and **at rest**, not zero-knowledge end-to-end encryption.
- Rate limiting is in-process memory. Multi-instance production needs a shared store for global limits.
- Regex/content filters reduce abuse; they are not a complete moderation system.
- XSS on the frontend origin remains serious because the access token is in JavaScript memory. CSP and markdown URL filtering reduce that risk; they do not eliminate it.
- Schema changes currently use startup `create_all` plus column patches in `backend/app/db_migrate.py`, not a full Alembic history.

## Important files

| Area | Path |
|------|------|
| App entry | `backend/app/main.py` |
| Settings / fail-closed checks | `backend/app/config.py` |
| Auth routes | `backend/app/routers/auth.py` |
| Chat routes | `backend/app/routers/chat.py` |
| Chat crypto | `backend/app/services/message_crypto.py` |
| Guardrails | `backend/app/services/chat_guardrails.py` |
| Deploy | `render.yaml` |
| Tests | `backend/tests/` |
