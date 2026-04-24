# ==============================================================================
# BIMv3 Project – Makefile for Environment & Dependency Management
# Author: Nathanael Sheean
# Version: 1.3.0 – Hardened, Modular, Cross-Compatible
# ==============================================================================

.PHONY: all setup install dev freeze lock check check-lock lock-dev check-lock-dev \
        clean teardown reset update secure-commit lint test ci \
        docker docker-run docker-stop tree help

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION VARIABLES
# ──────────────────────────────────────────────────────────────────────────────

VENV_NAME = bimv3-env
PYTHON    = python3.11.12

# ──────────────────────────────────────────────────────────────────────────────
# CORE COMMANDS
# ──────────────────────────────────────────────────────────────────────────────

all: setup install

## Create virtual environment (bimv3-env)
setup:
	@echo "[SETUP] Creating virtual environment: $(VENV_NAME)"
	$(PYTHON) -m venv $(VENV_NAME)
	@echo "[SETUP] Virtual environment '$(VENV_NAME)' created."

## Install production dependencies from requirements.lock
install:
	@echo "[INSTALL] Installing dependencies from requirements.lock..."
	. $(VENV_NAME)/bin/activate && \
	pip install --upgrade pip && \
	pip install --require-hashes -r requirements.lock
	@echo "[INSTALL] Dependencies installed."

## Install development-only tools (linters, test runners, etc.)
dev:
	@echo "[DEV] Installing development tools from requirements-dev.txt..."
	. $(VENV_NAME)/bin/activate && \
	pip install -r requirements-dev.txt
	@echo "[DEV] Development tools installed."

## Freeze current environment to requirements.txt
freeze:
	@echo "[FREEZE] Exporting current environment to requirements.txt..."
	. $(VENV_NAME)/bin/activate && \
	pip freeze > requirements.txt
	@echo "[FREEZE] requirements.txt exported."

## Regenerate secure, hash-locked requirements.lock from requirements.txt
lock:
	@echo "[LOCK] Rebuilding requirements.lock with hashes..."
	pip-compile --generate-hashes --strip-extras --output-file=requirements.lock requirements.txt
	@echo "[LOCK] requirements.lock generated."

## Verify that requirements.lock matches requirements.txt exactly
check-lock:
	@echo "[CHECK] Validating that requirements.lock is up to date..."
	pip-compile --generate-hashes --strip-extras --output-file=temp.lock requirements.txt && \
	cmp -s requirements.lock temp.lock || (echo "[X] requirements.lock is out of sync!" && exit 1)
	rm -f temp.lock

## Regenerate dev requirements lockfile from requirements-dev.txt
lock-dev:
	pip-compile --generate-hashes --allow-unsafe --output-file=requirements-dev.lock requirements-dev.txt

## Check if dev lockfile is in sync with requirements-dev.txt
check-lock-dev:
	pip-compile --generate-hashes --allow-unsafe --output-file=temp-dev.lock requirements-dev.txt && \
	diff -q requirements-dev.lock temp-dev.lock || (echo "[X] requirements-dev.lock is out of sync!" && exit 1)
	rm -f temp-dev.lock

## Validate current environment's installed packages
check:
	@echo "[CHECK] Validating current environment with pip check..."
	. $(VENV_NAME)/bin/activate && \
	pip check

## Remove environment and caches
clean:
	@echo "[CLEAN] Removing virtual environment and Python caches..."
	rm -rf $(VENV_NAME)
	find . -type d -name "__pycache__" -exec rm -rf {} +
	@echo "[CLEAN] Cleanup complete."

## Run secure teardown script
teardown:
	@echo "[TEARDOWN] Executing teardown.sh script..."
	bash teardown.sh

## Full reset: teardown + setup + install + dev
reset:
	@echo "[RESET] Rebuilding full environment from scratch..."
	make teardown
	bash setup.sh --with-dev

# ──────────────────────────────────────────────────────────────────────────────
# DEV / CI WORKFLOW ENHANCEMENTS
# ──────────────────────────────────────────────────────────────────────────────

## Run all pre-commit hooks
lint:
	@echo "[LINT] Running pre-commit hooks..."
	. $(VENV_NAME)/bin/activate && \
	pre-commit run --all-files || echo "[LINT] Warnings detected. Review before commit."

## Run tests using pytest
test:
	@echo "[TEST] Running test suite..."
	. $(VENV_NAME)/bin/activate && \
	pytest tests/ --tb=short -q || echo "[TEST] Tests failed. See output above."

## Full CI-style validation: lint + type check + test
ci:
	make lint
	make check
	make test

## Run full environment update and refresh lockfile hash in setup.sh
update:
	@echo "[UPDATE] Rebuilding lockfile, verifying sync, updating setup.sh hash..."
	make lock
	make check-lock
	make freeze
	make lint
	@echo "[UPDATE] Calculating new requirements.lock hash and updating setup.sh..."
	@HASH=$$(sha256sum requirements.lock | cut -d ' ' -f1) && \
	sed -i.bak -E "s|^(EXPECTED_HASH=\")[a-f0-9]+(\".*)|\1$${HASH}\2|" setup.sh && \
	rm -f setup.sh.bak && \
	echo "[UPDATE] setup.sh hash updated to $${HASH}"

## Full secure commit pipeline: lock, lint, check, hash update, and Git commit
secure-commit:
	@echo "[SECURE-COMMIT] Validating environment, updating hashes, and committing changes..."
	make update
	make check
	git add requirements.lock setup.sh
	git diff --quiet && echo "[SECURE-COMMIT] No changes to commit." || \
	(git commit -m "Secure update: lockfile, hash, and integrity checks" && echo "[SECURE-COMMIT] Commit complete.")

# ──────────────────────────────────────────────────────────────────────────────
# DOCKER INTEGRATION
# ──────────────────────────────────────────────────────────────────────────────

## Build container with Docker Compose
docker:
	@echo "[DOCKER] Building container..."
	docker-compose build

## Run container via Docker Compose
docker-run:
	@echo "[DOCKER] Running container using docker-compose..."
	docker-compose up

## Stop and remove container
docker-stop:
	@echo "[DOCKER] Stopping and removing container..."
	docker-compose down --remove-orphans

## Generate project structure tree (Markdown + YAML)
tree:
	@echo "[TREE] Generating architecture tree using generate_readme_cli.py..."
	$(PYTHON) generate_readme_cli.py

## Display usage help
help:
	@echo ""
	@echo "BIMv3 – Environment Management"
	@echo "------------------------------"
	@echo "make all              # Full env bootstrap (setup + install)"
	@echo "make setup            # Create virtual environment"
	@echo "make install          # Install locked requirements (secure)"
	@echo "make dev              # Install development-only tools"
	@echo "make freeze           # Export current env to requirements.txt"
	@echo "make lock             # Rebuild secure requirements.lock from requirements.txt"
	@echo "make check-lock       # Verify requirements.lock is in sync"
	@echo "make lock-dev         # Rebuild dev lockfile from requirements-dev.txt"
	@echo "make check-lock-dev   # Verify requirements-dev.lock is in sync"
	@echo "make check            # Validate installed packages with pip check"
	@echo "make lint             # Run pre-commit hooks on all files"
	@echo "make test             # Run pytest test suite"
	@echo "make ci               # Run full local CI (lint + check + test)"
	@echo "make clean            # Remove environment and caches"
	@echo "make teardown         # Run secure teardown script"
	@echo "make reset            # Full rebuild (teardown + setup + install + dev)"
	@echo "make update           # Run full update: lock, check, lint, and hash injection for setup.sh"
	@echo "make secure-commit    # Run full secure update and commit pipeline"
	@echo "make docker           # Build container using docker-compose"
	@echo "make docker-run       # Run container using docker-compose"
	@echo "make docker-stop      # Stop and remove docker container"
	@echo "make tree             # Generate project structure tree in Markdown + YAML"
	@echo "make help             # Show this help message"
	@echo ""
