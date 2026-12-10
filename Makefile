PYTHON ?= uv run python
TARGET ?= analiza

.PHONY: help setup install hooks test tests pytest ruff ruff-fix fix format format-check pyright checks clean run \
	eksploracja binning_entropia spike trendy awarie anomalie rca predykcja clustering raport

help:
	@echo "Available targets:"
	@echo "  setup / install  Sync dev dependencies and install git hooks"
	@echo "  hooks            Install pre-commit, pre-push, and commit-msg hooks"
	@echo "  format           Format files in $(TARGET) with ruff"
	@echo "  format-check     Check formatting in $(TARGET) with ruff"
	@echo "  ruff             Run ruff linter on $(TARGET)"
	@echo "  ruff-fix / fix   Auto-fix ruff lint issues in $(TARGET)"
	@echo "  pyright          Run pyright type checker on $(TARGET)"
	@echo "  test / pytest    Run pytest on $(TARGET)"
	@echo "  checks           Run format-check, ruff, pyright, and pytest on $(TARGET)"
	@echo "  run <analysis>   Run analiza/*_<analysis>/src/main.py"
	@echo "  clean            Remove generated caches and analysis outputs"

setup:
	uv sync --group dev
	uv run pre-commit install --install-hooks

install: setup

hooks:
	uv run pre-commit install --install-hooks

test:
	uv run pytest $(TARGET)

tests: test

pytest: test

ruff:
	uv run ruff check $(TARGET)

ruff-fix:
	uv run ruff check $(TARGET) --fix

fix: ruff-fix

format:
	uv run ruff format $(TARGET)

format-check:
	uv run ruff format $(TARGET) --check

pyright:
	uv run pyright $(TARGET)

checks: format-check ruff pyright test

ANALYSIS ?= $(word 2,$(MAKECMDGOALS))
ANALYSIS_DIR := $(firstword $(wildcard analiza/*_$(ANALYSIS)))
ANALYSIS_MAIN := $(ANALYSIS_DIR)/src/main.py

# Użycie: make run <analysis>
# np: make run eksploracja
# Warunek: analiza/*_<analysis>/src/main.py musi istnieć, w przeciwnym razie make zwróci błąd.
run:
	@if [ -z "$(ANALYSIS)" ]; then \
		echo "Usage: make run <analysis>"; \
		exit 2; \
	elif [ -z "$(ANALYSIS_DIR)" ]; then \
		echo "No src/main.py found for analysis '$(ANALYSIS)'."; \
		exit 1; \
	else \
		$(PYTHON) "$(ANALYSIS_MAIN)"; \
	fi

eksploracja binning_entropia spike trendy awarie anomalie rca predykcja clustering raport:
	@:

clean:
	rm -rf .pytest_cache .ruff_cache
	rm -f analiza/*/wyniki/*
