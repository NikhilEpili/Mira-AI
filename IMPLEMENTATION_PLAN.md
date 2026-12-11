# Mira multi-user MVP — implementation plan

## What already exists (reuse)

| Area | Location | Notes |
|------|----------|--------|
| API shell | `backend/app/main.py` | FastAPI + CORS + `create_all` lifespan |
| Auth | `auth.py`, `security.py` | JWT + bcrypt |
| Per-user AI history | `CoachMessage` + `coach.py` | Isolated by `user_id` — shared `ai_coach.py` |
| Workouts / progress | `workouts.py`, `progress.py`, `workout_generator.py` | Extend, do not rewrite |
| UI shell | Next.js `AppShell`, `AuthGate`, `api.ts` | Add role-aware nav + trainer views |

**Stack note:** Frontend is **Next.js 16** (not Vite React) with Tailwind 4 — matches product requirements; backend defaults to SQLite for fast demo; set `DATABASE_URL` to PostgreSQL + `asyncpg` for production-shaped deploys.

## Simplest demo architecture (~30 min path)

```text
Trainer (React) ──REST──► FastAPI ──► SQL DB
Client  (React) ──REST──►     ├──► Shared LLM client (OpenAI-compatible OR Gemini)
                              └──► Rule-based demo coach (labeled, no fake LLM)
```

- **One** `generate_coach_reply()` loads profile + last N messages per `user_id`.
- Trainers use dashboard REST; clients use existing coach chat + workouts.

## Milestones

1. **Roles & relationships** — `User.role`, `trainer_id`, extended `FitnessProfile`, session status.
2. **Trainer API** — list clients, client detail, assign plan, approve/reject modification requests.
3. **Client workout flows** — complete / skip (reason) / miss; modification requests; meal suggestions.
4. **AI & safety** — configurable `AI_PROVIDER`, demo fallback prefix, missed-workout / substitution logic in fallback + system prompt.
5. **Frontend** — register role + trainer email; `/trainer` dashboard; client nutrition + skip/request on workouts; onboarding diet/equipment.

## Demo script

1. Register trainer `coach@mira.demo` / password `demo12345`.
2. Register client with trainer email; complete onboarding.
3. Client: chat with MIRA, skip a session, request shorter workout.
4. Trainer: open dashboard, approve/reject request, view completions/misses.