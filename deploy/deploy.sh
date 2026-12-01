#!/usr/bin/env bash
# Deploy questline to the VPS. Idempotent: safe to re-run.
#
#   ./deploy/deploy.sh
#
# Requires: SSH host alias `cloudru` with docker + docker compose v2 installed.
set -euo pipefail

HOST="${HOST:-cloudru}"
REMOTE_DIR="${REMOTE_DIR:-/opt/questline}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# The SPA is built here, not on the 1 vCPU box, and only the output is uploaded.
echo "==> building the SPA"
(cd "$ROOT/frontend" && npm ci && npm run build)

echo "==> syncing $ROOT -> $HOST:$REMOTE_DIR"
ssh "$HOST" "sudo mkdir -p $REMOTE_DIR && sudo chown \$(id -u):\$(id -g) $REMOTE_DIR"
rsync -az --delete \
    --exclude '.git' \
    --exclude '.venv' \
    --exclude '__pycache__' \
    --exclude '.pytest_cache' \
    --exclude '.ruff_cache' \
    --exclude 'frontend/node_modules' \
    --exclude 'frontend/dist' \
    --exclude '.env' \
    --exclude '.env.production' \
    "$ROOT/" "$HOST:$REMOTE_DIR/"

echo "==> uploading the SPA"
ssh "$HOST" "mkdir -p $REMOTE_DIR/frontend/dist"
rsync -az --delete "$ROOT/frontend/dist/" "$HOST:$REMOTE_DIR/frontend/dist/"

echo "==> ensuring .env.production exists"
ssh "$HOST" "cd $REMOTE_DIR && if [ ! -f .env.production ]; then
    umask 077
    printf 'APP_ENV=production\nLOG_LEVEL=INFO\nJWT_SECRET=%s\nPOSTGRES_DB=questline\nPOSTGRES_USER=questline\nPOSTGRES_PASSWORD=%s\n' \
        \"\$(openssl rand -base64 48 | tr -d '\\n')\" \
        \"\$(openssl rand -base64 24 | tr -d '\\n/+=' | cut -c1-24)\" > .env.production
    echo 'generated .env.production'
  else
    echo '.env.production already present'
  fi"

echo "==> building and starting"
ssh "$HOST" "cd $REMOTE_DIR && docker compose --env-file .env.production -f compose.prod.yaml build --pull api && \
    docker compose --env-file .env.production -f compose.prod.yaml up -d && \
    docker image prune -f >/dev/null"

# mayak-caddy terminates TLS for questline.dvzverev.ru. Joining it to the compose
# network is not persisted by docker, so re-attach on every deploy.
ssh "$HOST" "docker network connect $(basename "$REMOTE_DIR")_default mayak-caddy-1 2>/dev/null \
    || echo 'caddy already on network'"

echo "==> waiting for health"
for i in $(seq 1 30); do
    if ssh "$HOST" "curl -fsS -m 3 http://127.0.0.1:8001/health >/dev/null"; then
        echo "healthy: $(ssh "$HOST" 'curl -fsS -m 3 http://127.0.0.1:8001/health')"
        exit 0
    fi
    sleep 2
done

echo "!! health check failed; last 40 log lines:"
ssh "$HOST" "cd $REMOTE_DIR && docker compose --env-file .env.production -f compose.prod.yaml logs --tail 40 api"
exit 1
