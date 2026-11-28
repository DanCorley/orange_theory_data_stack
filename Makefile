ifneq (,$(wildcard ./.env))
    include .env
    export
endif

VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
DUCKLAKE_CATALOG := $(CURDIR)/data/ducklake/catalog.sqlite
DUCKLAKE_DATA := $(CURDIR)/data/ducklake/files
LIGHTDASH_DATA_DIR := $(CURDIR)/data/ducklake
LIGHTDASH_CLI := npx --yes @lightdash/cli@3.414.1
LIGHTDASH_ADMIN_EMAIL ?= local@lightdash.test

.DEFAULT_GOAL := help

.PHONY: help setup venv requirements run full-refresh compact run-dbt lint format test precommit lightdash lightdash-up lightdash-down lightdash-reset lightdash-logs lightdash-login lightdash-bootstrap lightdash-lint lightdash-deploy lightdash-upload

help:
	@echo "Common:"
	@echo "  make setup             Create .env and install dependencies"
	@echo "  make run               Load data and build dbt views"
	@echo "  make lightdash         Start Lightdash (initializes if needed)"
	@echo "  make lightdash-down    Stop Lightdash"
	@echo ""
	@echo "Lightdash:"
	@echo "  make lightdash-deploy  Update models/explores"
	@echo "  make lightdash-upload  Update charts/dashboards"
	@echo "  make lightdash-lint    Validate YAML"
	@echo "  make lightdash-logs    Follow logs"
	@echo "  make lightdash-reset   Remove Lightdash metadata (destructive)"
	@echo ""
	@echo "Development:"
	@echo "  make full-refresh      Reload raw tables"
	@echo "  make compact           Compact DuckLake files"
	@echo "  make run-dbt           Run dbt only"
	@echo "  make lint              Run SQLFluff"
	@echo "  make format            Run Ruff"
	@echo "  make test              Run tests"
	@echo "  make precommit         Run pre-commit"

setup:
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env - fill in your Orange Theory credentials."; fi
	$(MAKE) venv
	@echo "Next: edit .env, then run 'make run' and 'make lightdash-bootstrap'."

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

lightdash: lightdash-bootstrap

lightdash-up:
	LIGHTDASH_DATA_DIR="$(LIGHTDASH_DATA_DIR)" docker compose -f docker-compose.lightdash.yml up -d --wait

lightdash-down:
	LIGHTDASH_DATA_DIR="$(LIGHTDASH_DATA_DIR)" docker compose -f docker-compose.lightdash.yml down

lightdash-reset:
	LIGHTDASH_DATA_DIR="$(LIGHTDASH_DATA_DIR)" docker compose -f docker-compose.lightdash.yml down -v

lightdash-logs:
	LIGHTDASH_DATA_DIR="$(LIGHTDASH_DATA_DIR)" docker compose -f docker-compose.lightdash.yml logs -f -n 20

lightdash-login:
	cd lightdash && $(LIGHTDASH_CLI) login http://localhost:8080 --email $(LIGHTDASH_ADMIN_EMAIL)

lightdash-bootstrap: lightdash-up
	$(PYTHON) scripts/bootstrap_lightdash.py

lightdash-lint:
	cd lightdash && $(LIGHTDASH_CLI) lint

lightdash-deploy:
	cd lightdash && $(LIGHTDASH_CLI) deploy --no-warehouse-credentials

lightdash-upload:
	cd lightdash && $(LIGHTDASH_CLI) upload -p . --force
