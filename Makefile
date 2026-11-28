ifneq (,$(wildcard ./.env))
    include .env
    export
endif

VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
DUCKLAKE_CATALOG := $(CURDIR)/data/ducklake/catalog.sqlite
DUCKLAKE_DATA := $(CURDIR)/data/ducklake/files

.DEFAULT_GOAL := help

.PHONY: help setup venv requirements run full-refresh compact run-dbt lint format test precommit

help:
	@echo "Common:"
	@echo "  make setup             Create .env and install dependencies"
	@echo "  make run               Load data and build dbt views"
	@echo ""
	@echo "Warehouse:"
	@echo "  make full-refresh      Reload raw tables"
	@echo "  make compact           Compact DuckLake files"
	@echo "  make run-dbt           Run dbt only"
	@echo ""
	@echo "Development:"
	@echo "  make lint              Run SQLFluff"
	@echo "  make format            Run Ruff"
	@echo "  make test              Run tests"
	@echo "  make precommit         Run pre-commit"

setup:
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env - fill in your Orange Theory credentials."; fi
	$(MAKE) venv
	@echo "Next: edit .env, then run 'make run'."

venv:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-dev.txt

requirements:
	$(PIP) install -q 'pip-tools==7.7.0'
	$(VENV)/bin/pip-compile requirements.in
	$(VENV)/bin/pip-compile requirements-dev.in

run:
	$(PYTHON) otf_pipeline.py

full-refresh:
	$(PYTHON) otf_pipeline.py --full-refresh

compact:
	$(PYTHON) -m helpers.maintenance

run-dbt:
	OTF_DUCKLAKE_CATALOG=$(DUCKLAKE_CATALOG) OTF_DUCKLAKE_DATA=$(DUCKLAKE_DATA) $(VENV)/bin/dbt build --project-dir duck_dbt --profiles-dir duck_dbt

lint:
	scripts/lint_sql.sh

format:
	$(VENV)/bin/ruff format .
	$(VENV)/bin/ruff check --fix .

test:
	$(VENV)/bin/pytest

precommit:
	$(VENV)/bin/pre-commit run --all-files
