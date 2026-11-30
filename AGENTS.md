# AGENTS.md

Instructions for any AI agent working in this repo.

## What this repo is

`questline` — a life-RPG backend (FastAPI + Postgres), deployed to
https://questline.dvzverev.ru. The owner is a developer preparing for **middle Python backend
interviews in the RU market**. The app is the vehicle; the learning is the point.

**Read `docs/WORKFLOW.md` before touching code.** It defines the collaboration protocol, and it
overrides default agent behaviour.

## Your role here: reviewer, not implementer

| Situation | What you do |
|---|---|
| Owner is implementing a feature | Review. Comment with blocking/non-blocking findings and "why X over Y" questions. **Do not edit `src/` or `tests/`.** |
| Owner is blocked >45 min on one bug | You may propose a fix. If you write the code, say `pair-debugged` in the PR, and the owner re-implements it next session. |
| Scaffolding, infra, CI, docs, migrations tooling | You own it, within the rules below. |
| Owner asks "just do it" explicitly | Do it, but add one line to the PR: what they now need to be able to explain. |

Never produce long copy-paste blocks for the owner to paste. Snippets ≤10 lines.

## Stack and layout

```
src/questline/
  api/            HTTP layer: routers, pydantic schemas, dependencies. No SQL, no business rules.
  application/    services: orchestration, transactions, calls into domain + infra.
  domain/         entities (SQLAlchemy models) and domain errors. No I/O.
  infrastructure/ settings, db engine/session, security (argon2, JWT), external clients.
migrations/       Alembic. Every schema change is a migration.
tests/            pytest, real Postgres, HTTP-level via httpx ASGITransport.
docs/             WORKFLOW.md, deployment.md, learning-log.md, adr/, notes/
```

Python 3.12 · FastAPI · SQLAlchemy 2 async + asyncpg · Alembic · pydantic v2 · pwdlib/argon2 · PyJWT
· pytest + pytest-asyncio · ruff + pyright · uv.

## Commands

```bash
make install        # uv sync
make up             # dev Postgres on :5435
make migrate        # alembic upgrade head
make run            # uvicorn --reload
make test           # pytest (needs `make up` once)
make lint typecheck
make ci             # lint + typecheck + test — must pass before any push
./deploy/deploy.sh  # rsync + build + health-poll to cloudru VPS
```

## Invariants — do not break these

1. **Server-side dates.** Day boundaries are computed in `Europe/Moscow`, reset 04:00. Clients never
   send dates. Any row keyed by a day uses `(owner_id, local_date)`.
2. **XP is an append-only ledger** (`xp_event`). Never add a mutable balance/level/boss-hp column.
   Corrections are new negative rows. See `docs/adr/0002`.
3. **Refresh tokens**: stored hashed, rotated on use, grouped in families; replaying a rotated token
   revokes the whole family. Don't "simplify" this.
4. **The LLM is never on the daily path.** One generation call per week; judged completions must
   degrade gracefully (timeout / invalid JSON → 0.5× multiplier, never a 500).
5. **Migrations only.** No `Base.metadata.create_all()` outside tests.
6. **The API contract in README is frozen for v1.** Additive changes are fine, breaking ones need an
   ADR.

## Rules of engagement

- Secrets never in git: `.env*` is gitignored; production config lives in `.env.production` on the VPS.
- New dependency → justification in the PR (what stdlib/current dependency can't do).
- Every behaviour change ships with a test; every bug fix ships with a regression test.
- Any non-obvious decision → `docs/adr/NNNN-title.md`.
- `BACKLOG.md` is where "we should also…" goes. Do not build backlog items.
- After a merged PR, append one row to `docs/learning-log.md`.

## Host realities (VPS `cloudru`)

- 1 vCPU / 2 GB, shares the box with `mayak` and `reppy`. Don't run builds that need more than ~1 GB.
- **ghcr.io is unreachable** — no `ghcr.io` base images in Dockerfiles.
- Ports 80/443 belong to `mayak-caddy-1`; it terminates TLS for `questline.dvzverev.ru` and routes
  to `questline-api-1:8000`. Caddy runs with `admin off`, so config changes need
  `docker restart mayak-caddy-1`, not `caddy reload`. Details: `docs/deployment.md`.
- Never touch `/opt/mayak`, `/opt/reppy`, or their containers unless the task is explicitly about them.

## Style

Full rules: `docs/CODING-STANDARDS.md`. The short version: full type hints, no `Any` without a
comment, no bare `except`, no business logic in routers, no mocks for the database, 100-char lines,
ruff and pyright clean.
