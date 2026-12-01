# questline

[![ci](https://github.com/dmitriy-zverev/questline/actions/workflows/ci.yml/badge.svg)](https://github.com/dmitriy-zverev/questline/actions/workflows/ci.yml)

Life-RPG backend. Turn daily routines into quests, earn XP into an append-only ledger, damage a weekly boss.

Live: **https://questline.dvzverev.ru/docs**

Solo v1. Eight tables. One LLM call per day. Everything else deterministic.

## Stack

Backend: FastAPI · SQLAlchemy 2 (async) · asyncpg · Alembic · PostgreSQL 16 · argon2 (pwdlib) ·
PyJWT · pytest against a real Postgres · ruff + pyright.

Frontend: Vite · React · TypeScript · TanStack Query · Tailwind · Playwright.

Both: GitHub Actions · Docker Compose · Caddy.

## Run it

```bash
cp .env.example .env          # fill JWT_SECRET
make install
make up                       # Postgres on :5435
make migrate
make run                      # http://localhost:8000/docs
```

Tests (needs `make up` once):

```bash
make test
```

Frontend (needs the API on :8000; the dev server proxies `/api` to it):

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run typecheck && npm test && npm run build
npm run e2e        # six flows against https://questline.dvzverev.ru
```

Types come from the API: `OPENAPI_URL=http://localhost:8000/openapi.json npm run gen`.

## Decisions

- **Append-only `xp_event` ledger**, never a mutable balance. Levels, attributes, streaks and boss
  damage are all derived by query. See `docs/adr/0002`.
- **Server-side day boundary**: `Europe/Moscow`, reset at 04:00. Day-keyed rows are
  `(owner_id, local_date)`; clients never send dates.
- **Refresh-token families with reuse detection**: replaying a rotated token revokes the whole
  family. See `src/questline/application/auth.py`.
- **LLM is on the weekly path, not the daily one**: one generation call per week, judged completions
  are bounded (`multiplier ∈ {0.5, 0.75, 1.0}`), malformed output falls back to 0.5×.

## API (v1, frozen)

```
POST /auth/register   POST /auth/login   POST /auth/refresh   POST /auth/logout   GET /auth/me
GET  /health
```

Auth responses return only an access token; the refresh token is set as an `HttpOnly` cookie scoped
to `/api/auth`. See `docs/adr/0003-frontend.md`.

Next: quest templates, `/quests/today`, completions + evidence, judge, XP ledger, attributes, boss.

## Docs

- `AGENTS.md` — instructions for AI agents (review protocol, invariants, host constraints)
- `docs/CODING-STANDARDS.md` — layering, DB, async, errors, testing, git rules
- `docs/WORKFLOW.md` — how we work: the per-feature loop and the rules that make it practice
- `docs/deployment.md` — how the VPS setup is wired (Caddy, DNS, secrets, rollback)
- `docs/api-coverage.md` — every endpoint × test × client × browser flow
- `docs/learning-log.md` — one entry per merged PR
- `docs/adr/` — architecture decision records
- `BACKLOG.md` — everything explicitly deferred
