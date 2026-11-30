# Backlog

Everything here is deliberately **not** being built before the v1 ships (Jan 18, 2027). Adding an
item to this file is the answer to "we should also…".

## Post-v1 (Feb 2027+)

- Party play: invites, 4-member cap, shared boss damage, leaderboard
- Inventory / loot / currency
- Classes and a real skill tree
- PWA install + offline queue
- Telegram bot as a second client
- Embedded display (ESP32 / e-ink) polling a read-only endpoint

## Engineering debt, deferred on purpose

- Rate limiting on `/auth/login` and `/auth/register` (needs Redis or an in-process limiter)
- Email verification and password reset (needs a mail provider)
- Refresh-token cleanup job
- Request-id propagation in logs
- Load test at 50 concurrent users
- Metrics: `/metrics` is not wired yet (only `/health`)

## Explicit non-goals

- Multi-tenancy
- Kubernetes
- Microservices
- Mobile native apps
