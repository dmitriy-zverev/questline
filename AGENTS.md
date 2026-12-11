# AGENTS.md

Instructions for any AI agent working in this repo.

## What this repo is

`questline` — a life-RPG web app: FastAPI + Postgres behind a Vite/React SPA, deployed at
https://questline.dvzverev.ru. Turn daily routines into quests, earn XP into an append-only ledger,
damage a weekly boss.

The repository is **public**. Write every file as if a stranger will read it: describe the system,
never the people, the machine, or the process around it. See "Public repository hygiene" below.

## Your role

| Situation | What you do |
|---|---|
| A feature has an issue or a spec | Implement it on a branch, with tests, and keep the layering rules below. |
| Something is ambiguous | Ask one question, or pick the documented default and say which you picked. |
| A change touches auth, the ledger, or the day-boundary rules | Re-read the invariants first; these are the parts that cannot be "simplified". |

## Stack and layout

```
src/questline/
  api/            HTTP layer: routers, pydantic schemas, dependencies. No SQL, no business rules.
  application/    services: orchestration, transactions, calls into domain + infra.
  domain/         entities (SQLAlchemy models) and domain errors. No I/O.
  infrastructure/ settings, db engine/session, security (argon2, JWT), external clients.
migrations/       Alembic. Every schema change is a migration.
tests/            pytest, real Postgres, HTTP-level via httpx ASGITransport.
frontend/         Vite + React + TypeScript SPA. e2e/ holds the Playwright flows.
docs/             deployment.md, api-coverage.md, adr/
```

Python 3.12 · FastAPI · SQLAlchemy 2 async + asyncpg · Alembic · pydantic v2 · pwdlib/argon2 · PyJWT
· pytest + pytest-asyncio · ruff + pyright · uv · Vite · React · TanStack Query · Playwright.

## Commands

```bash
make install        # uv sync
make up             # dev Postgres on :5435
make migrate        # alembic upgrade head
make run-backend    # uvicorn --reload
make run-frontend   # vite dev server on :5173
make test           # pytest (needs `make up` once)
make lint typecheck
make ci             # lint + typecheck + test — must pass before any push
./deploy/deploy.sh  # build the SPA, sync, rebuild the API, poll /health
```

Frontend: `cd frontend && npm ci && npm run dev | typecheck | test | build | e2e`.

## Invariants — do not break these

1. **Server-side dates.** Day boundaries are computed in `Europe/Moscow`, reset 04:00. Clients never
   send dates. Any row keyed by a day uses `(owner_id, local_date)`.
2. **XP is an append-only ledger** (`xp_event`). Never add a mutable balance/level/boss-hp column.
   Corrections are new negative rows. See `docs/adr/0002`.
3. **Refresh tokens** live in an `HttpOnly` cookie scoped to `/api/auth`; only the access token
   reaches JavaScript, and only in memory. They are stored hashed, rotated on use, grouped in
   families; replaying a rotated token revokes the whole family. Don't "simplify" this.
4. **The LLM is never on the daily path.** One generation call per week; judged completions must
   degrade gracefully (timeout / invalid JSON → 0.5× multiplier, never a 500).
5. **Migrations only.** No `Base.metadata.create_all()` outside tests.
6. **The API contract in README is frozen for v1.** Additive changes are fine, breaking ones need an
   ADR.
7. **Client types come from the API.** Regenerate `frontend/src/api/schema.d.ts` when the contract
   changes; CI fails on drift.

## Public repository hygiene

The repository is public. Anything committed becomes permanent and searchable.

- **No internal infrastructure.** No server addresses, SSH aliases, hostnames of other services,
  container names outside this project, backup paths, or notes about what else runs on the machine.
  Deployment docs describe the shape and the commands, not the environment.
- **No secrets, and no "example" secrets that are real.** `.env*` is gitignored except `.env.example`,
  which contains placeholders only.
- **No personal or career context.** No notes about learning, interviews, job search, plans, hours
  spent, or who reviews what. Describe the software, not the person building it.
- **No local-only notes.** Working notes live in `docs/private/`, which is gitignored.
- **Screenshots and traces** are not committed; CI keeps them as short-lived artifacts.
- Before committing, ask: would I be comfortable with this line quoted in a code review by a
  stranger? If not, it does not belong in the repo.

## Text

- User-facing text lives in `src/questline/messages.py` (API) and `frontend/src/messages.ts` (SPA).
- Values that may differ per environment live in `Settings`, with defaults pointing at the messages
  module. Never inline a message in a router, service or component.
- Tests assert the text a caller sees, not the constant that produced it.

## Rules of engagement

- Secrets never in git: `.env*` is gitignored; production config lives in `.env.production` on the
  server.
- New dependency → justification in the PR (what stdlib/current dependency can't do).
- Every behaviour change ships with a test; every bug fix ships with a regression test.
- Any non-obvious decision → `docs/adr/NNNN-title.md`.
- `BACKLOG.md` is where "we should also…" goes. Do not build backlog items.
- Update `docs/api-coverage.md` when an endpoint gains a caller or a browser flow.

## Style

Full rules: `docs/CODING-STANDARDS.md`. The short version: full type hints, no `Any` without a
comment, no bare `except`, no business logic in routers, no literal text at call sites, schema
constraints as `Annotated` aliases, no mocks for the database, 100-char lines, ruff and pyright
clean.
