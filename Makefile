CLI = uv run python -m app.cli
RUN = sudo docker compose run --rm backend
RUN_SUPABASE = sudo docker compose run --rm --no-deps -e DB_BACKEND=supabase backend

ENV_FILE = .env
LIMIT ?= 2

# Self-documenting: every target with a "## description" shows up in `make help`.
help: ## Show this help
	@echo "Usage: make <target> [VAR=value]"
	@echo
	@echo "Targets:"
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "  \033[36m%-17s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo
	@echo "Signals (need OPENROUTER_API_KEY in .env; one LLM call per client):"
	@echo "  make signals                    next 2 clients without signals, in the order of"
	@echo "                                  backend/fixtures/signals_priority.json"
	@echo "  make signals LIMIT=5            next 5 clients without signals"
	@echo "  make signals CLIENTS=C-05       refresh exactly C-05, even if it already has signals"
	@echo "  make signals CLIENTS=C-01,C-05  refresh exactly these (comma-separated, no spaces;"
	@echo "                                  LIMIT is ignored when CLIENTS is set)"
	@echo "  make signals-all                refresh all 15 clients"
	@echo
	@echo "  Results go to the database and backend/fixtures/signals.json. A failed call keeps"
	@echo "  that client's old signals. The output ends with token totals and a per-client average."

.DEFAULT_GOAL := help

.PHONY: help up down migrate seed migrate-supabase seed-supabase signals signals-all test test-backend test-frontend types

up: $(ENV_FILE) ## Build and start db, backend and frontend (app :3000, API :8000)
	sudo docker compose up --build -d

down: $(ENV_FILE) ## Stop the containers (Postgres data in ./pgdata is kept)
	sudo docker compose down

migrate: $(ENV_FILE) ## Create the tables in local Postgres
	$(RUN) $(CLI) migrate

seed: $(ENV_FILE) ## Load data/ into local Postgres (safe to re-run)
	$(RUN) $(CLI) seed

migrate-supabase: $(ENV_FILE) ## Create the tables in Supabase (needs SUPABASE_DB_URL)
	$(RUN_SUPABASE) $(CLI) migrate --supabase

seed-supabase: $(ENV_FILE) ## Load data/ into Supabase (needs SUPABASE_URL, SUPABASE_KEY)
	$(RUN_SUPABASE) $(CLI) seed

signals: $(ENV_FILE) ## Refresh LLM client signals (LIMIT=n or CLIENTS=C-01,C-05; see below)
	$(RUN) $(CLI) signals --limit $(LIMIT) $(if $(CLIENTS),--clients $(CLIENTS))

signals-all: $(ENV_FILE) ## Refresh LLM client signals for every client
	$(RUN) $(CLI) signals --all

test: test-backend test-frontend ## Run all tests and checks (backend + frontend)

test-backend: $(ENV_FILE) ## Backend: pytest + mypy
	sudo docker compose run --rm -e DB_BACKEND=postgres backend sh -c "uv run pytest && uv run mypy app tests"

test-frontend: $(ENV_FILE) ## Frontend: Vitest, tsc, lint
	sudo docker compose run --rm --no-deps frontend sh -c "npm test && npx next typegen && npx tsc --noEmit && npm run lint"

types: $(ENV_FILE) ## Regenerate frontend/lib/api-types.ts from the API schema
	sudo docker compose run --rm --no-deps backend uv run python -m app.cli openapi > frontend/openapi.json
	sudo docker compose run --rm --no-deps frontend npx openapi-typescript openapi.json -o lib/api-types.ts

$(ENV_FILE):
	cp .env.example $(ENV_FILE)
