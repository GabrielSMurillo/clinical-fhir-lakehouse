DBT := uv run dbt
DBT_ARGS := --project-dir transform --profiles-dir transform

.PHONY: setup data build index eval serve test lint all

setup:
	uv sync

data: ## Regenerate the synthetic cohort (needs Java 17+)
	scripts/generate_data.sh

build: ## Build bronze, silver and gold, and run every dbt test
	mkdir -p build
	$(DBT) build $(DBT_ARGS)

index: ## Embed gold.gold_encounter_summary and build the search index
	uv run python -m search.index

eval: ## Measure recall@5 and MRR@10, and fail below evals/thresholds.json
	uv run python -m evals.run

serve: ## Search API on http://127.0.0.1:8000/docs
	uv run uvicorn search.api:app --port 8000

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .

all: setup lint build index test eval
