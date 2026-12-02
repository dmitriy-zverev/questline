# Deployment

Live at **https://questline.dvzverev.ru** (TLS terminated by a Caddy reverse proxy on the same host).

## Shape

```
:443  edge proxy (TLS, certificates)
        └── web:80        static SPA + /api proxy, built from the Caddyfile in this repo
              └── api:8000      FastAPI (publishes 127.0.0.1:8001 for debugging)
                    └── db:5432      PostgreSQL, volume questline_pgdata
```

The API container also publishes `127.0.0.1:8001` so it can be reached over an SSH tunnel; nothing
else on the host can.

## Configuration

Production config lives in `.env.production` on the server, never in git:

| Variable | Purpose |
|---|---|
| `APP_ENV` | must be `production`; the settings model refuses the development JWT secret when set |
| `LOG_LEVEL` | `INFO` in production |
| `JWT_SECRET` | signing key, at least 32 characters |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | database credentials |

`deploy/deploy.sh` generates the file on first run with random values and leaves it alone afterwards.

## Deploying a change

```bash
./deploy/deploy.sh
```

Builds the SPA locally (not on the server), rsyncs the repository and `frontend/dist`, rebuilds the
API image, brings the stack up, and polls `/health` for 60 s, printing logs on failure. Migrations
run on container start, before uvicorn.

## Reverse proxy

The site is served by a shared edge proxy on the host. Its site block points at `web:80`; the
`/api` routing lives in the `Caddyfile` committed here, so path rules are versioned with the code.

If the edge proxy config changes, validate before restarting it:

```bash
docker exec <edge-proxy-container> caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
docker restart <edge-proxy-container>
```

## Rollback

The previous API image stays on the host for one deploy:

```bash
docker compose --env-file .env.production -f compose.prod.yaml up -d --no-build api
```

For the frontend, check out the previous commit and re-run `./deploy/deploy.sh` — the SPA is static
files, so the rollback is the same command with different content.

## Host notes

- The box is small (1 vCPU). SPA builds happen on the developer machine, and container memory
  limits are set in `compose.prod.yaml`.
- Base images come from Docker Hub. Registry mirrors that are unreachable from the host must not
  appear in the Dockerfile.
