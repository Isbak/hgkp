.PHONY: install dev test test-unit test-integration lint format format-check \
        type-check check clean pre-commit-install pre-commit-run

UV      := uv
PYTHON  := uv run python
PYTEST  := uv run pytest
RUFF    := uv run ruff
MYPY    := uv run mypy

install:
	$(UV) sync --all-extras

dev:
	$(UV) run uvicorn hgkp.integrations.fastapi.app:app --reload --host 0.0.0.0 --port 8000

test:
	$(PYTEST)

test-unit:
	$(PYTEST) tests/unit/ -v

test-integration:
	$(PYTEST) tests/integration/ -v

lint:
	$(RUFF) check src/ tests/

format:
	$(RUFF) format src/ tests/ examples/

format-check:
	$(RUFF) format --check src/ tests/ examples/

type-check:
	$(MYPY) src/hgkp/

check: lint format-check type-check test

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	rm -f .coverage coverage.xml

pre-commit-install:
	$(UV) run pre-commit install

pre-commit-run:
	$(UV) run pre-commit run --all-files
