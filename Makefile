.DEFAULT_GOAL := help

UV := uv

-include .env
export

.PHONY: help install up down db migrate revision test smoke lint typecheck ci psql run-backend run-frontend

help: ## Show targets
	@grep -hE '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install: ## Install deps (creates .venv + uv.lock)
	$(UV) sync

up: ## Start Postgres
	docker compose up -d db

down: ## Stop everything
	docker compose down

db: ## psql into the dev database
	PGPASSWORD=questline psql -h localhost -p 5435 -U questline -d questline

psql: db ## Alias

migrate: ## Apply migrations
	$(UV) run alembic upgrade head

revision: ## New migration: make revision m="message"
	$(UV) run alembic revision --autogenerate -m "$(m)"

run-backend: ## Run the API with reload (http://localhost:8000/docs)
	$(UV) run uvicorn questline.main:app --reload

run-frontend: ## Run the SPA dev server (http://localhost:5173, proxies /api to :8000)
	cd frontend && npm run dev

test: ## Run test suite against a real Postgres
	$(UV) run pytest -q

smoke: ## Curl smoke test against a running API (BASE_URL defaults to :8000)
	./scripts/smoke.sh

lint: ## ruff check + format check
	$(UV) run ruff check .
	$(UV) run ruff format --check .

typecheck: ## pyright
	$(UV) run pyright

ci: lint typecheck test ## Everything CI runs
