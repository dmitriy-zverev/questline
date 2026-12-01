# API coverage

Single place to answer "does anything call this?" and "is this tested?".

Update in the same PR that adds an endpoint or a client call — an endpoint with no client and no
test is either dead code or an untested promise.

**Legend** — Backend test: name in `tests/`. Client: `-` = not called by the SPA yet.
Playwright: `-` = not exercised in a browser flow.

## Auth

| Endpoint | Backend test | Client | Playwright |
|---|---|---|---|
| `POST /auth/register` | `test_register_returns_token_pair`, `test_register_duplicate_email_conflicts`, `test_register_normalizes_email_case`, `test_register_rejects_short_password` | login screen | F1 register → today |
| `POST /auth/login` | `test_login_success`, `test_login_wrong_password_is_401`, `test_login_unknown_email_is_401` | login screen | F2 wrong password; F1 |
| `POST /auth/refresh` | `test_refresh_rotates_the_token`, `test_refresh_reuse_revokes_the_family`, `test_refresh_unknown_token_is_401` | api client (on 401, once) | F3 reload stays logged in |
| `POST /auth/logout` | `test_logout_revokes_refresh_token` | header dropdown | F6 logout → /login |
| `GET /auth/me` | `test_me_requires_token`, `test_me_rejects_garbage_token`, `test_me_returns_current_user` | app shell (guard) | F3, F6 |

## Ops

| Endpoint | Backend test | Client | Playwright |
|---|---|---|---|
| `GET /health` | `test_health_ok` | `-` (deploy poll + external uptime only) | `-` |

`/health` is intentionally not rendered anywhere in the UI: it is an infrastructure probe.

## Planned (not implemented — do not build UI against these)

| Endpoint | Backend test | Client | Playwright |
|---|---|---|---|
| `POST /quest-templates` | — | `/today` modal | F4 |
| `GET /quest-templates` | — | `/today` modal | F4 |
| `PATCH /quest-templates/{id}` | — | `/today` modal | — |
| `DELETE /quest-templates/{id}` | — | `/today` modal | — |
| `GET /quests/today` | — | `/today` | F5 |
| `POST /quests/{id}/complete` | — | `/today` | F5 |
| `GET /me/streaks` | — | `/week` | — |
| `GET /boss` | — | `/week` | F5 (bar moves) |
| `GET /metrics/xp` | — | `/week` (chart) | — |

## Playwright flows (the whole suite)

| Id | Flow |
|---|---|
| F1 | register → redirected to `/today` |
| F2 | login with wrong password → error shown, stays on `/login` |
| F3 | reload `/today` → still logged in (refresh cookie) |
| F4 | create a template in the modal → it appears today |
| F5 | check off a quest → XP total increases, boss bar moves |
| F6 | logout → `/today` redirects to `/login` |

Six flows, one file. A seventh needs a reason in the PR.
