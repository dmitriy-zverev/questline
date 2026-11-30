# Learning log

One entry per merged PR. Three things learned, one thing still fuzzy. Newest first.

| Date | Shipped | Learned | Still fuzzy |
|---|---|---|---|
| 2026-11-30 | auth: argon2 + JWT + rotating refresh tokens, deployed to https://questline.dvzverev.ru | argon2 params come from pwdlib's recommended preset; refresh tokens are stored **hashed** like passwords; a token family lets one reuse revoke every descendant session; `with_for_update()` serialises concurrent rotation | why `expire_on_commit=False` matters for async sessions in every request path, not just tests |

## Format

```
| YYYY-MM-DD | what shipped, one line | 1. ... 2. ... 3. ... | the thing you'd fail a question on |
```
