# ADR-0003 — Frontend: Vite SPA, same-origin, cookie refresh

- **Status**: accepted
- **Date**: 2026-12-01
- **Deciders**: owner

## Context

The API is live and typed, but there is no UI. The owner is solo, has ~14 h/week, and the
frontend is a delivery vehicle, not the interview subject: the goal is "fast, crisp, and cheap to
maintain by one person", not maximum expressiveness. The product is entirely behind login, so
SEO and public rendering do not matter.

## Decisions

1. **Vite + React + TypeScript SPA.** No SSR, no Next.js, no server-side rendering framework.
   The API is the only server; the SPA is static files.
2. **Same origin.** Caddy serves `frontend/dist` and proxies `/api/*` to `questline-api-1:8000`.
   No second host, no CORS in production, cookies work with `SameSite=Lax`.
3. **UI**: Tailwind + vendored shadcn/ui primitives (Button, Input, Card, Dialog). Components are
   copied into the repo, so no upstream version can break the build.
4. **Contract**: `openapi-typescript` generates `src/api/schema.d.ts` from the running
   `/openapi.json` via `npm run gen`. The generated file is committed; CI fails if it drifts.
5. **Screens (v1)**: `/login`, `/today`, `/week`. Templates are a modal inside `/today`; settings is
   a dropdown containing "logout". No more routes without a new ADR.
6. **Tokens**: refresh token moves to an `httpOnly; Secure; SameSite=Lax` cookie set by the API,
   scoped with `Path=/api/auth` and `Max-Age` equal to the refresh TTL. The access token lives in
   memory only. `localStorage` is never used for credentials.
7. **Layout**: mobile-first single column; desktop is the same column centered. Bottom tab bar on
   small screens, side rail above 768 px. One layout, no separate desktop design.
8. **State**: `react-router-dom` for URLs, TanStack Query for all server state. No global store.
9. **Loading/error**: skeletons on first load, inline retry banner on error. **No optimistic
   updates in v1** — the judge call already makes completion non-instant, and a silent rollback is
   worse than a 200 ms wait.
10. **CI**: `tsc --noEmit`, `vite build`, Vitest on every PR; Playwright (6 flows) on `main` and on
    PRs touching `frontend/` or `src/`.
11. **Performance budget** (checked at review, measured with `vite build` + Lighthouse):
    initial JS ≤ 150 KB gzip, LCP ≤ 1.5 s on throttled 4G, no web fonts, no image > 50 KB.

## Consequences

- **Backend change required before the first screen**: `POST /auth/login|register|refresh` must set
  the refresh cookie, `POST /auth/logout` must clear it, and `POST /auth/refresh` must read the
  cookie instead of the body. This is a breaking change to the frozen v1 contract and gets its own
  PR + tests (`Set-Cookie` is `HttpOnly`, refresh works with an empty body, logout clears it).
- Development needs `allow_credentials=True` for `http://localhost:5173`, since the dev SPA and the
  dev API are different origins. Production needs no CORS at all.
- `SameSite=Lax` is sufficient CSRF protection for same-origin POSTs; no CSRF token in v1. Revisit
  if the SPA ever moves to another origin.
- The SPA cannot be built against endpoints that do not exist yet, so v1 ships auth-only UI and the
  quest screens land after the quest endpoints do.

## Rejected

- **HTMX/Jinja in the FastAPI app** — least code, but nothing reusable and nothing to discuss in a
  React-heavy frontend question; also weak for the future offline case.
- **Next.js** — solves SEO and server rendering this product does not need, at the cost of a second
  server process on a 1 vCPU box.
- **Vercel / Cloudflare Pages** — a second deploy target and cross-site cookies for zero benefit.
- **MUI/Chakra** — a theme to fight and 200+ KB of components for four primitives.
- **Redux/Zustand** — server state belongs in the query cache.
- **tRPC** — the API is the interview artifact; it stays a plain, documented HTTP contract.
