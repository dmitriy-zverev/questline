# Learning log

One entry per merged PR. Three things learned, one thing still fuzzy. Newest first.

| Date | Shipped | Learned | Still fuzzy |
|---|---|---|---|
| 2026-12-01 | web shell: cookie refresh auth, SPA behind Caddy, 6 Playwright flows | refresh tokens belong in httpOnly cookies scoped by `Path`, because JS-readable storage turns any XSS into a month-long session theft; `SameSite=Lax` covers CSRF for same-origin POSTs; a 401-refresh-retry must be deduped or two parallel calls replay a rotated token and revoke the family; a 204 is a success with no body, not a JSON parse error | why `Path=/api/auth` is what keeps the cookie off every other request — and what breaks if Caddy stops stripping `/api` |
| 2026-11-30 | auth: argon2 + JWT + rotating refresh tokens, deployed to https://questline.dvzverev.ru | argon2 params come from pwdlib's recommended preset; refresh tokens are stored **hashed** like passwords; a token family lets one reuse revoke every descendant session; `with_for_update()` serialises concurrent rotation | why `expire_on_commit=False` matters for async sessions in every request path, not just tests |

## Format

```
| YYYY-MM-DD | what shipped, one line | 1. ... 2. ... 3. ... | the thing you'd fail a question on |
```
