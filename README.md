# Forr

Forr lets small businesses put an AI agent on WhatsApp and Telegram. The agent answers customers from the business's own product catalogue and knowledge, sends Paystack checkout links in the chat, and hands the conversation to a person when it can't help. Owners manage everything from a web dashboard.

- **What to build next:** [forr-build-roadmap.md](forr-build-roadmap.md)
- **What the site should be (pages, links, data, AI):** the Site Blueprint, a Claude Doc. Code follows the blueprint.
- **How the code is organised:** [CODEBASE_EXPLANATION.md](CODEBASE_EXPLANATION.md)

## Tech stack

| Part | Technology |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 3 |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2 (async), Pydantic 2, Alembic |
| Database | PostgreSQL 16, run locally with Docker Compose |
| AI | Groq API (`openai/gpt-oss-120b` for the agent, `llama-3.3-70b-versatile` for reading product files) |
| Channels and payments | Twilio (WhatsApp), Telegram Bot API, Paystack |

## Run it locally

You need Docker Desktop, Python 3.12 and Node.js 20 or newer.

**1. Settings.** Copy `.env.example` to `.env` in the repository root and fill it in. There is one `.env` for the whole project; `backend/app/config.py` lists every key. `SECRET_KEY` and `ENCRYPTION_KEY` are required, and `.env.example` shows how to generate them.

**2. Database.**

```powershell
docker compose up -d
```

Data is kept in the Docker volume `forr_pgdata`, so it survives restarts.

**3. Backend** (http://localhost:8000, API docs at `/docs`).

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements-dev.txt
alembic upgrade head
python run.py
```

Alembic is the only thing that creates or changes tables, so run `alembic upgrade head` after pulling new migrations.

**4. Frontend** (http://localhost:3000). It forwards `/api/*` to the backend.

```powershell
cd frontend
npm install
npm run dev
```

## Tests

```powershell
cd backend
venv\Scripts\python.exe -m pytest
```

Database tests in `backend/tests/integration` run only when `TEST_DATABASE_URL` points at an empty, throwaway Postgres database; otherwise they are skipped. `backend/scripts/manual_checks` holds older scripts you run by hand against a running server; they are not part of the test suite.

Frontend checks: `npx tsc --noEmit`, `npm run lint` and `npm run build` in `frontend/`.
