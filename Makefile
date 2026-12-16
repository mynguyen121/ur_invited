# UR Invited ETL. `make run` is the single entry point once the database is reachable.
VENV   ?= .venv
PY     := $(VENV)/bin/python
ETL    := $(PY) -m ur_invited_etl

.DEFAULT_GOAL := help
.PHONY: help install test lint format validate transform load run run-lenient db-up db-down clean

help:  ## list targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

$(VENV)/bin/activate: pyproject.toml
	python3 -m venv $(VENV)
	$(PY) -m pip install --quiet --upgrade pip
	$(PY) -m pip install --quiet -e ".[dev]"
	@touch $(VENV)/bin/activate

install: $(VENV)/bin/activate  ## create .venv and install the package + dev tools

test: install  ## unit tests (+ DB integration tests when a database is reachable)
	$(PY) -m pytest

lint: install  ## ruff lint + format check
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .

format: install  ## auto-format
	$(PY) -m ruff format .
	$(PY) -m ruff check --fix .

validate: install  ## extract + transform + validate (no database needed)
	$(ETL) validate

transform: install  ## write cleaned CSVs to data/processed (no database needed)
	$(ETL) transform

load: install  ## load data/processed into the database
	$(ETL) load

run: install  ## full pipeline: transform -> validate -> load -> verify
	$(ETL) run

run-lenient: install  ## like run, but quarantine bad rows in data/rejects instead of aborting
	$(ETL) run --lenient

db-up:  ## start a local MariaDB in Docker (optional)
	docker compose up -d --wait db

db-down:  ## stop the Docker MariaDB (data volume is kept)
	docker compose down

clean:  ## remove generated files (not the database)
	rm -rf data/processed data/rejects logs reports .pytest_cache .ruff_cache
