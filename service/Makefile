.PHONY: install
install:
	uv sync

.PHONY: test
test:
	uv run pytest

.PHONY: lint
lint:
	uv run ruff check

.PHONY: typecheck
typecheck:
	uv run ty check

.PHONY: format
format:
	uv run ruff format

.PHONY: requirements
requirements:
	uv pip compile pyproject.toml > requirements.txt

.PHONY: dev
dev:
	uv run uvicorn fairsharing_plugin_service:create_app --factory --env-file .env --reload --proxy-headers --host "0.0.0.0" --port 8000

.PHONY: build
build:
	uv build

.PHONY: dist
dist: build
	uv dist
