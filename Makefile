.PHONY: setup data index retrieve evaluate notebook all clean-cache

setup:
	uv sync --extra dev
	@test -f .env || cp .env.example .env
	@echo "Edit .env to set OPENROUTER_API_KEY"

data:
	uv run python scripts/00_fetch_data.py

index:
	uv run python scripts/01_build_indices.py

retrieve:
	uv run python scripts/02_run_retrieval.py

evaluate:
	uv run python scripts/03_evaluate.py

notebook:
	uv run jupyter notebook notebooks/results.ipynb

all: data index retrieve evaluate

clean-cache:
	@echo "This will delete results/ and data/cache/. Re-running costs real money."
	@echo "Pass FORCE=1 to confirm: make clean-cache FORCE=1"
	@test "$(FORCE)" = "1" && rm -rf results/*.json data/cache/ || exit 1
