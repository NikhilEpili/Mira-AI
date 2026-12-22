# MIRA — AI-Powered Personal Fitness Coaching

Multi-user fitness platform with **trainer** and **client** roles: workout assignment, progress tracking, modification approvals, and a shared AI engine (Mira) with **per-client isolated chat history**.

## Stack

| Layer | Tech |
|-------|------|
| Frontend | Next.js 16 (App Router), React 19, Tailwind CSS 4 |
| Backend | FastAPI, SQLAlchemy 2 (async), SQLite (dev) or PostgreSQL |
| Auth | JWT + bcrypt |
| AI | **Ollama** (local/free), OpenAI-compatible API, or Google Gemini (`AI_PROVIDER`); rule-based **demo fallback** when unset or API errors |

## Quick start

### Backend

Use **Python 3.11 or 3.12**.

```bash
cd backend
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

For a **clean demo database** (recommended on first run):

```bash
del mira.db
```

```bash
uvicorn app.main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Demo credentials

Local-only seed when the database is empty (`SEED_DEMO_DATA=true` and `ENVIRONMENT` is not production):

| Role | Email | Password |
|------|--------|----------|
| Trainer | `trainer@mira.demo` | `MiraDemo123!` |
| Client | `alex@mira.demo` | `MiraDemo123!` |
| Client | `sarah@mira.demo` | `MiraDemo123!` |

Alex: gym / muscle gain / non-veg. Sarah: home / weight loss / vegetarian. Production deploys refuse demo seeding. Client self-registration requires the trainer email **and** invite code shown on the trainer dashboard.

## API overview

All routes are under `/api/v1`:

| Prefix | Purpose |
|--------|---------|
| `/auth` | Register, login, me |
| `/trainer` | Dashboard, clients, assign/preview workouts, exercise substitute, approve/reject modifications |
| `/client` | Client dashboard, meals, modification requests |
| `/chat` | Mira chat (isolated per client). `/coach/chat` remains as an alias |
| `/workouts` | Active plan, complete/skip sessions |
| `/profile` | Fitness & diet profile |
| `/progress` | Progress entries & stats |

## Environment

| Variable | Purpose |
|----------|---------|
| `ENVIRONMENT` | `development` or `production` |
| `SECRET_KEY` | JWT signing; production requires a unique value of at least 32 characters |
| `CHAT_ENCRYPTION_KEY` | AES-256-GCM key material for chat at rest; required in production |
| `DATABASE_URL` | `sqlite+aiosqlite:///./mira.db` or `postgresql+asyncpg://...` |
| `AI_PROVIDER` | `ollama` (free local), `openai`, or `gemini` |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | Local Ollama OpenAI-compatible API (default `http://127.0.0.1:11434/v1`, `llama3.2`) |
| `OPENAI_API_KEY` / `GEMINI_API_KEY` | Paid/cloud LLM keys when using those providers |
| `SEED_DEMO_DATA` | Local demo users only; production startup fails if this is true |
| `TRUST_PROXY_HEADERS` | Set `true` only behind a trusted reverse proxy |
| `NEXT_PUBLIC_API_URL` | Frontend → API base (default `http://localhost:8000`) |

### Free local AI with Ollama

1. Install [Ollama](https://ollama.com) (Windows: `winget install Ollama.Ollama`).
2. Pull a model: `ollama pull llama3.2` (or `qwen2.5:7b`, `mistral`, etc.).
3. In `backend/.env`: set `AI_PROVIDER=ollama` and `OLLAMA_MODEL` to the tag you pulled.
4. Restart the API. Ollama must stay running in the background.

Without a working LLM (no key, Ollama stopped, or API error), Mira responses are prefixed with **`[Demo mode — rule-based coach, not a live LLM]`**.

## Workout generation engine

Deterministic plan builder (Kinetic exercise catalog + template splits):

- **Catalog:** `backend/data/exercises_catalog.json` (generated via `backend/scripts/import_kinetic_exercises.py` from [kinetic-place/exercises-db](https://github.com/kinetic-place/exercises-db)); HYROX extras in `hyrox_extensions.json`.
- **DB tables:** `exercises`, `split_templates` (seeded on API startup).
- **Trainer APIs:** `POST /api/v1/trainer/clients/{publicId}/preview-workout`, `POST /api/v1/trainer/substitute-exercise`.
- **Natural language:** `trainer_notes` on assign is parsed into `WorkoutGenerationConfig` (rules + optional Mira LLM), then exercises are selected with strict equipment filtering and validation warnings on the plan.

## Project layout

```text
Mira-AI/
  backend/app/              FastAPI, models, Mira chat actions, seed
  backend/app/services/workout_engine/   Templates, catalog, generator, parsing
  backend/data/             Exercise catalog JSON
  frontend/src/             Client + trainer dashboards
```

## License

MIT