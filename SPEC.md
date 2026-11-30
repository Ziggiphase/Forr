# Forr — Project Specification

## Stack Decision (Phase 0.3)

| Layer | Technology | Rationale |
|---|---|---|
| **Backend** | FastAPI (Python) | Closest to ML background; handles AI-agent calls naturally |
| **Frontend** | Next.js (React + TypeScript) | Most common modern choice; deepest AI tooling training exposure |
| **Database** | PostgreSQL | Reliable, battle-tested relational DB |
| **Local DB** | Docker Compose (Postgres 16) | Consistent dev environment |

---

## Project Structure

```
Forr/
├── frontend/        → Next.js app (port 3000)
├── backend/         → FastAPI app (port 8000)
├── docker-compose.yml → Postgres (port 5432)
├── .env.example     → Environment variable template
├── SPEC.md          → This file
└── README.md        → Quick-start guide
```

---

## Conventions

- **API prefix**: All backend API routes live under `/api/v1/`
- **Frontend proxy**: Next.js rewrites `/api/*` → `http://localhost:8000/api/*` in development
- **Database migrations**: Managed only by Alembic (in `backend/alembic/`); the app does not create tables on startup
- **Environment variables**: One `.env` at the repository root (never committed), read by `backend/app/config.py`; template in `.env.example`
- **Git workflow**: One phase = one clean, reviewable increment; confirm before moving on

---

## Build Roadmap

The roadmap lives in one place: [forr-build-roadmap.md](forr-build-roadmap.md). The pages, links, data and AI features the site should have are in the Site Blueprint (a Claude Doc), which the code follows.
