# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT

.PHONY: help install man dev test lint format type-check security verify-versions clean check demo

PYTHON ?= python3
VENV ?= .venv
PYTEST ?= $(if $(wildcard $(VENV)/bin/pytest),$(VENV)/bin/pytest,pytest)
RUFF ?= $(if $(wildcard $(VENV)/bin/ruff),$(VENV)/bin/ruff,ruff)
BLACK ?= $(if $(wildcard $(VENV)/bin/black),$(VENV)/bin/black,black)
MYPY ?= $(if $(wildcard $(VENV)/bin/mypy),$(VENV)/bin/mypy,mypy)
MAN_PYTHON ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,$(PYTHON))
VHS ?= $(shell which vhs 2>/dev/null || echo /opt/homebrew/bin/vhs)

demo: ## Generate terminal demo animation gif using vhs
	$(VHS) .github/demo.tape


help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# GNUmakefile, which GNU make reads first, has the Unix install contract.
ifndef GNUMAKEFILE_LOADED
install: ## Install production dependencies
	pip install -e .
endif

dev: ## Install all dependencies (including dev)
	pip install -e . pytest pytest-cov ruff black mypy bandit

test: ## Run unit tests with the 100% line+branch coverage gate
	$(PYTEST) tests/ \
		--cov=camt_exceptions --cov-branch \
		--cov-report=term-missing --cov-fail-under=100 -v

lint: ## Run linters (ruff + black check)
	$(RUFF) check camt_exceptions/ tests/ fuzz/
	$(BLACK) --check camt_exceptions/ tests/ fuzz/

format: ## Auto-format code (ruff fix + black)
	$(RUFF) check --fix camt_exceptions/ tests/ fuzz/
	$(BLACK) camt_exceptions/ tests/ fuzz/

type-check: ## Run mypy type checking
	$(MYPY) camt_exceptions/

security: ## Run security scan (bandit)
	bandit -r camt_exceptions/ -c pyproject.toml 2>/dev/null || bandit -r camt_exceptions/ -ll 2>/dev/null || true

verify-versions: ## Verify version consistency across all project manifests
	$(PYTHON) scripts/verify_versions.py

man: ## Generate the manual pages in build/man from the CLI definition
	$(MAN_PYTHON) scripts/gen_cli_docs.py --out-dir $(or $(BUILD),build)

clean: ## Remove build artifacts and caches
	rm -rf build/ dist/ camt_exceptions-*.data/ *.egg-info .eggs/
	rm -rf .pytest_cache/ .mypy_cache/ .ruff_cache/ htmlcov/
	rm -rf coverage.xml .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete 2>/dev/null || true

check: lint type-check test verify-versions ## Run all verification gates
