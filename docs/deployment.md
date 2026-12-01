# Deployment

Live at **https://questline.dvzverev.ru** (Let's Encrypt, auto-renewed by Caddy).

## Shape

```
Internet :443
  └── mayak-caddy-1  (owns 80/443 on the host, serves mayak / reppy / dvzverev.ru / questline)
        └── questline-web-1:80     (static SPA + /api proxy, Caddyfile in this repo)
              └── questline-api-1:8000   (questline_default network)
                    └── questline-db-1:5432  (postgres, volume questline_questline_pgdata)
```

The API container also publishes `127.0.0.1:8001` for debugging via SSH tunnel; nothing else on the
host can reach it.

## One-time host setup (already done)

1. `/opt/questline` owned by `zverev`, populated by `deploy/deploy.sh`.
2. `.env.production` generated on the server (never in git):
   `APP_ENV=production`, `LOG_LEVEL=INFO`, `JWT_SECRET`, `POSTGRES_DB`, `POSTGRES_USER`,
   `POSTGRES_PASSWORD`.
3. Caddy site block added to `/opt/mayak/deploy/Caddyfile` (backup:
   `Caddyfile.bak-20261130-questline`), and `mayak-caddy-1` joined to the `questline_default`
   network:

   ```caddyfile
   questline.dvzverev.ru {
       encode zstd gzip
       reverse_proxy questline-web-1:80
   }
   ```

   `questline-web-1` serves `frontend/dist` and proxies `/api/*` to `questline-api-1:8000`
   using the `Caddyfile` committed in this repo, so routing rules live in version control
   rather than on the host.

   `docker network connect questline_default mayak-caddy-1`
   (`deploy.sh` re-runs this, so a recreated network self-heals.)

4. DNS: `questline.dvzverev.ru A 82.202.136.235`.

## Deploying a change

```bash
./deploy/deploy.sh
```

rsync → build → `up -d` → poll `/health` for 60 s → print logs on failure. Migrations run on
container start, before uvicorn.

## Reloading Caddy

`admin off` is set in mayak's global block, so `caddy reload` is unavailable. Validate, then
restart the container (graceful, ~2 s, certificates persist in `mayak_caddy_data`):

```bash
docker exec mayak-caddy-1 caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
docker restart mayak-caddy-1
```

## Rollback

```bash
# previous image is still on the host for one deploy
ssh cloudru 'cd /opt/questline && docker compose --env-file .env.production -f compose.prod.yaml up -d --no-build api'
# or restore Caddy
ssh cloudru 'cp /opt/mayak/deploy/Caddyfile.bak-20261130-questline /opt/mayak/deploy/Caddyfile && docker restart mayak-caddy-1'
```

## Known constraints of this box

- 1 vCPU / 2 GB, shared with mayak and reppy. Current questline footprint: api ~70 MB, db ~40 MB;
  limits are 384 MB and 512 MB.
- **ghcr.io pulls fail here.** The Dockerfile must not use `ghcr.io` base images — it installs
  dependencies with pip from PyPI instead of uv.
- curl from inside the host to `https://questline.dvzverev.ru` works; some local resolvers cache the
  subdomain for a while after the first lookup.
