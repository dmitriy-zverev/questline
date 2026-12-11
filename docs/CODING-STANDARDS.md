# Coding standards

Non-negotiable for humans and agents. `AGENTS.md` covers the collaboration protocol; this file
covers the code.

## Python

- **Target 3.12.** Use `X | None`, `list[str]`, `match` where it reads better, `datetime.UTC`.
- **Type hints on every function signature**, including `-> None`. No untyped `Any`; if `Any` is
  unavoidable, add a one-line comment saying why.
- **Line length 100.** `ruff format` is the formatter — don't hand-format.
- **Imports**: absolute (`from questline.domain.models import User`), sorted by ruff, no
  `from x import *`, no conditional imports except `TYPE_CHECKING`.
- **No mutable default arguments.** No `dict`/`list` as default parameter values.
- **Early returns** over deep nesting; max ~40 lines per function. If longer, it's two functions.
- **Comments explain *why***, not what. The test: delete the line and re-read the code. If nothing
  is lost, the comment was noise — delete it. A comment earns its place only by recording a reason,
  a trade-off, or a constraint the code cannot show (why the cookie path is `/api/auth`, why the
  refresh is deduplicated, why a dummy hash is verified for unknown users).
- **No comment that describes the layer you are in.** "the service normalises the email", "the
  router calls the service", "this is the request body" — the file and the types already say it.

## Layering

```
api  ->  application  ->  domain / infrastructure
```

- **`api/`**: routers, pydantic schemas, dependencies. Parses input, calls one service, maps domain
  errors to HTTP. **Never** contains SQL, transactions, or business rules.
- **`application/`**: services. Take `AsyncSession`, own the transaction, raise domain errors, never
  raise `HTTPException`.
- **`domain/`**: SQLAlchemy models and `DomainError` subclasses. No I/O, no imports from `api/`.
- **`infrastructure/`**: settings, engine/session, security primitives, external clients. No business
  rules.

Violations look like: a router doing `session.execute(select(...))`, or a service importing
`fastapi.HTTPException`.

- **Routers unpack the request model; services never receive it.** `register_user(session,
  payload)` ties the application layer to the HTTP schema: a rename there edits two layers, and a
  field added for the client silently appears in the service. Pass values.
- **Call with keywords when two arguments share a type.** `(session, password, email)` compiles and
  fails at runtime; `email=…, password=…` does not.
- If a service genuinely needs five or more values, introduce a dataclass command in `application/`.
  The pydantic request model stays out of it either way.

## Database

- **Alembic only.** `make revision m="..."` then read the generated file — autogenerate misses
  `server_default`, enums as strings, and index names. Fix it before committing.
- **Constraints live in the database**: `NOT NULL`, `UNIQUE`, `FK ... ON DELETE CASCADE`, `CHECK`.
  Application validation is UX, not correctness.
- **Name things**: `uq_users_email`, `ix_refresh_tokens_user_id`, `fk_...`. Unnamed constraints are
  impossible to drop later.
- **Every FK used in a filter has an index.** Every hot query has an index that matches its
  `WHERE`/`ORDER BY` order.
- **Check the prefix before adding an index.** A composite `(user_id, created_at DESC, id DESC)`
  already serves `WHERE user_id = ?`; a second index on `user_id` is a duplicate prefix that costs
  writes and cache. Before adding one, run `EXPLAIN (ANALYZE, BUFFERS)` and look for `Index Only
  Scan` with `Heap Fetches: 0` — that is the evidence, not intuition. A fresh row set without
  `VACUUM` will show a `Bitmap Heap Scan` instead, which is a visibility-map artifact, not a missing
  index.
- **The model declares relationships; the migration declares indexes.** Marking a column
  `index=True` while the migration creates a composite index is drift: autogenerate will want a
  second index forever. Put the index in one place and comment why.
- **Transactions**: one `commit()` per request, at the service boundary. No implicit/nested commits.
  Write it as `async with transaction(session): …` (`infrastructure/db.py`): it commits once on
  success and rolls back on any exception, including cancellation.
- **A transaction does not translate errors.** The helper re-raises, and the service maps the
  specific failure it understands (`IntegrityError` → `EmailAlreadyRegistered`) at the call site,
  because only the caller knows which constraint was violated. A helper that turns every failure
  into one domain error throws away the information the caller needs.
- **Never nest.** A service called by another service takes the session and does not open its own
  transaction; the outermost service owns the commit.
- **No N+1**: use `selectinload`/`joinedload` explicitly and say so in a comment when it matters.
- **Append-only tables** (`xp_event`, `llm_call`): never `UPDATE`, never `DELETE`. Corrections are new
  rows.

## Async

- No blocking I/O in a handler: no `requests`, no `time.sleep`, no sync file I/O on hot paths.
- Don't hold a DB session across an `await` on an external API call — fetch, close, then call, then
  write. (v1 rule: read what you need, release, call the LLM, then write.)
- `asyncio.gather` only for genuinely independent calls; otherwise sequential is clearer.
- An `@asynccontextmanager` is annotated `-> AsyncGenerator[T, None]`. `AsyncIterator` still works at
  runtime but is deprecated in the typeshed stubs, and the editor will say so forever.

## Errors

| Layer | Raises |
|---|---|
| `domain/` | `DomainError` subclasses (`EmailAlreadyRegistered`, `InvalidRefreshToken`, …) |
| `application/` | the same domain errors; never framework exceptions |
| `api/` | `HTTPException` only when translating a domain error or a dependency failure |

- No bare `except`. Catch the narrowest type; `except Exception` needs `# noqa: BLE001` and a comment.
- Never leak internals: no stack traces, SQL, or driver messages in a response body.
- Failure modes are part of the feature: what happens if Postgres is down, the LLM times out, the
  input is adversarial. Each merge states it in the PR.

HTTP mapping used in this codebase:

```
400 malformed input          401 unauthenticated / bad credentials / expired token
403 authenticated but not allowed   404 not found (or 404 instead of 403 for other users' rows)
409 conflict (duplicate email, version clash)   422 pydantic validation
429 rate limited   503 dependency unavailable
```

## Security

- Passwords: argon2id via pwdlib. Never log, never return, never send to an LLM.
- Tokens: access JWT ≤15 min; refresh stored as SHA-256 hash with family tracking.
- Secrets come from the environment; `settings` is the only place that reads env vars.
- Logs contain ids, never emails-with-content, tokens, evidence text, or prompts.
- User-supplied text that reaches an LLM is untrusted input, not instructions.

## Testing

- **Real Postgres**, no DB mocks. `tests/conftest.py` runs real migrations; fixtures truncate tables.
- Two levels per feature: **HTTP-level** (status, shape, auth) and **service-level** (the rules).
- One behaviour per test; the name states the behaviour: `test_refresh_reuse_revokes_the_family`.
- Arrange–Act–Assert, no branching in tests, no `sleep`.
- Fixtures stay in `conftest.py`; no per-file copies.
- Every bug gets a regression test in the same PR. Every bug found in production gets one before the
  fix.

## Messages and configuration

Two homes for text, and nothing in between:

| Kind | Lives in | Example |
|---|---|---|
| A message the product emits | `src/questline/messages.py` (API), `frontend/src/messages.ts` (SPA) | `INVALID_CREDENTIALS`, `messages.login.errors.emailTaken` |
| A value an operator may change per environment | `Settings`, read from the environment | `APP_TITLE`, `ALLOW_ORIGINS`, `DEFAULT_DAILY_TARGET_XP` |

- **No literal text in routers, services, middleware or components.** `detail="Invalid email or
  password"` in a router is a review failure; `detail=messages.INVALID_CREDENTIALS` is the norm.
- A `Settings` default that is also a message points at the messages module (`app_title: str =
  messages.APP_TITLE`), so the module stays the single source and the environment stays an override,
  not a second copy of it.
- Messages with variables are functions, not f-strings at the call site:
  `passwordHint(min: int) -> str`.
- **Tests assert the observable text**, not the constant. A wording change should break the test that
  enforces the contract; that is the point of asserting it.
- Log messages are for operators, not users: they may be inline, but they carry ids and event names,
  never emails, tokens, evidence text or prompts.
- Before adding a piece of text, ask: could this differ between development and production? If yes
  it is configuration; if no it is a message. Both have a home; the call site has neither.

## Schemas

Field rules are declared **once**, as `Annotated` aliases at the top of `api/schemas.py`, and composed
by the models:

```python
QuestTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
XpReward = Annotated[int, Field(ge=1, le=200)]


class QuestTemplateCreate(BaseModel):
    title: QuestTitle
    xp_reward: XpReward
```

- **Name the alias after the value**, not the endpoint: `Email`, `QuestTitle`, `XpReward`. A second
  model that needs the same rule imports the alias; it does not restate the numbers.
- **`Field(...)` inside a class body is a copy.** It drifts the moment another model needs the same
  constraint, and review cannot see that the two disagree without diffing them by eye.
- **Use `StringConstraints(strip_whitespace=True, ...)` for human input.** Stripping runs before the
  length check, so `"   "` fails `min_length=1` instead of passing as three characters.
- **Optional means `T | None = None`.** Never make a field required and then accept an empty string.
- **Create, update and read are separate models.** The update model makes every field optional so a
  PATCH can send a subset; reusing the create model forces callers to send everything.
- **Read models set `from_attributes=True`** and never inherit from request models. The response
  shape is the contract; the request shape is an input filter.
- **Aliases carry the rule, defaults belong to the parameter**: `limit: PageLimit = 20`.
- **Path spelling**: with `APIRouter(prefix="/quest-templates")`, declare `@router.post("")`. A
  `"/"` path makes the real URL `/quest-templates/` and `POST /quest-templates` answers 307.
- **Normalise once, at the boundary.** Whitespace and case folding belong to the alias
  (`BeforeValidator`/`AfterValidator` on `Email`), never to the service, the query or the client.
  Services receive canonical values and must not call `.strip().lower()` again: a second
  normalisation is a second rule, and the two eventually disagree about some input.
- **Do not normalise on the client as a substitute.** The browser may help the person type, but the
  API canonicalises what it receives; a value that reaches a service unnormalised is a bug in the
  schema, not a service problem.

## API conventions

- JSON in, JSON out, `snake_case` fields, ISO-8601 UTC timestamps with offset.
- Lists: `limit` (default 20, max 100) + `offset` for v1; cursor pagination needs an ADR.
- Dates a client shows are computed server-side in `Europe/Moscow`.
- Errors: `{"detail": "human readable"}`; machine-readable codes only when a client must branch.
- Additive changes are safe; renames/removals need an ADR and a version note in the README.

## Git

- Branch: `feat/...`, `fix/...`, `test/...`, `docs/...`, `ci/...`, `chore/...`.
- Commits: imperative, lowercase, one logical change; body explains *why*. Conventional prefixes
  (`feat:`, `fix:`, `test:`, `docs:`, `ci:`, `refactor:`) are expected.
- Red commit before green is encouraged: `test: assert refresh reuse revokes the family` may land
  failing on a branch.
- Squash on merge. PR template must be filled — empty "Why" is a rejected PR.
- `make ci` green before push. A red CI run on a PR is a process bug, not a code bug.

## Docs

- Decision with alternatives → `docs/adr/NNNN-title.md` (context, decision, consequences).
- Endpoint changes → update `docs/api-coverage.md` (test, client, browser flow).
- README states the frozen v1 contract; keep it true or change it deliberately.
- Working notes that are not part of the product live in `docs/private/`, which is gitignored.

## Public repository

This repository is public and its history is permanent.

- **Describe the software, not the environment.** No server addresses, SSH aliases, hostnames of
  other services, neighbouring container names, backup paths, or what else the machine runs.
- **No personal or process context.** No notes about learning, interviews, hiring, hours, plans, or
  who reviews what.
- **No real values in examples.** `.env.example` holds placeholders; test fixtures use obviously
  fake data; generated accounts use plus-addressed throwaway addresses rather than a real person's.
- **No artifacts committed.** Screenshots, traces, coverage reports and build output are gitignored
  or produced in CI only.
- **Assume every line is quotable.** If a comment would look out of place in a public code review,
  it belongs in `docs/private/` instead.
