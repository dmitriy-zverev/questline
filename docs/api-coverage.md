# API coverage

Single place to answer "does anything call this?" and "is this tested?".

Update in the same PR that adds an endpoint or a client call — an endpoint with no client and no
test is either dead code or an untested promise.

**Legend** — Backend test: name in `tests/`. Client: `-` = not called by the SPA yet.
Playwright: `-` = not exercised in a browser flow.

## Auth

| Endpoint | Backend test | Client | Playwright |
|---|---|---|---|
| `POST /auth/register` | `test_register_returns_access_token_only`, `test_register_sets_the_refresh_cookie`, `test_register_duplicate_email_conflicts`, `test_register_normalizes_email_case`, `test_register_rejects_short_password` | `/login`, auth provider | F1 register → today |
| `POST /auth/login` | `test_login_success`, `test_login_sets_the_refresh_cookie_and_hides_it_from_the_body`, `test_login_wrong_password_is_401`, `test_login_unknown_email_is_401` | `/login`, auth provider | F2 wrong password; F1 |
| `POST /auth/refresh` | `test_refresh_rotates_the_cookie`, `test_refresh_reuse_revokes_the_family`, `test_refresh_reuse_clears_the_cookie`, `test_refresh_without_a_cookie_is_401`, `test_refresh_ignores_a_token_supplied_in_the_body`, `test_refresh_unknown_cookie_is_401_and_cleared` | auth provider (boot + one retry on 401) | F3 reload stays logged in |
| `POST /auth/logout` | `test_logout_revokes_the_cookie_token`, `test_logout_clears_the_cookie`, `test_logout_without_a_cookie_is_204`, `test_logout_with_an_unknown_cookie_is_204` | shell header / rail | F4 logout → /login |
| `GET /auth/me` | `test_me_requires_token`, `test_me_rejects_garbage_token`, `test_me_returns_current_user` | route guard | F3, F4 |

## Ops

| Endpoint | Backend test | Client | Playwright |
|---|---|---|---|
| `GET /health` | `test_health_ok` | shell footer status dot | `-` |

`/health` is a deploy probe and a quiet status dot in the shell footer — never a screen.

## Planned (not implemented — do not build UI against these)

| Endpoint | Backend test | Client | Playwright |
|---|---|---|---|
| `POST /quest-templates` | — | `/today` modal | — |
| `GET /quest-templates` | — | `/today` modal | — |
| `PATCH /quest-templates/{id}` | — | `/today` modal | — |
| `DELETE /quest-templates/{id}` | — | `/today` modal | — |
| `GET /quests/today` | — | `/today` | — |
| `POST /quests/{id}/complete` | — | `/today` | — |
| `GET /me/streaks` | — | `/week` | — |
| `GET /boss` | — | `/week` | — |
| `GET /metrics/xp` | — | `/week` (chart) | — |

## Playwright flows (the whole suite)

| Id | Flow |
|---|---|
| F1 | register → redirected to `/today` |
| F2 | wrong password → error shown, stays on `/login` |
| F3 | reload `/today` → still logged in (refresh cookie) |
| F4 | logout → `/today` redirects to `/login` |
| F5 | `/week` renders for a signed-in user, nav entry is disabled |
| F6 | `/today` unauthenticated → redirects to `/login` |

Six flows, one file (`frontend/e2e/flows.spec.ts`), run against the deployed stack. A seventh needs
a reason in the PR.

When quests ship, the planned flows are: create a template in the modal → it appears today; check
off a quest → XP total increases and the boss bar moves.
