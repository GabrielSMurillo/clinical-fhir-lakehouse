DBT := uv run dbt
DBT_ARGS := --project-dir transform --profiles-dir transform

.PHONY: setup data build test lint all

setup:
	uv sync

data: ## Regenerate the synthetic cohort (needs Java 17+)
	scripts/generate_data.sh

build: ## Build bronze, silver and gold, and run every dbt test
	mkdir -p build
	$(DBT) build $(DBT_ARGS)

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .

all: setup lint build test
