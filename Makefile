PYTHON ?= python
VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: install test integration-db lint typecheck check run docker-config docker-up

install:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.lock.txt

test:
	$(PY) -m pytest -m "not integration"

integration-db:
	docker compose --profile test up -d --wait db-test
	TEST_DATABASE_URL=postgresql+asyncpg://polymarket:polymarket@localhost:5433/polymarket_test $(PY) -m pytest -m integration

lint:
	$(PY) -m ruff check .

typecheck:
	$(PY) -m mypy app tests

check: lint typecheck test

run:
	$(PY) -m app.main

docker-config:
	docker compose config

docker-up:
	docker compose up --build
