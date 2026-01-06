# Dynamically configurable Makefile
# Values can be overridden via environment variables or command line

# Project configuration (can be overridden)
PROJECT_NAME ?= claude-proxy
PYTHON_VERSION ?= python3.12
PACKAGE_NAME ?= claude_proxy

# Server configuration with sensible defaults
# Override via command line: make dev PORT=3000
# Override via environment: PORT=3000 make dev
HOST ?= 0.0.0.0
PORT ?= 8000
WORKERS ?= 4
RELOAD ?= true

# Source and test directories
SRC_DIR ?= src
TESTS_DIR ?= tests
PACKAGE_PATH ?= $(SRC_DIR)/$(PACKAGE_NAME)

# uv executable
UV ?= uv

# Python command
PYTHON ?= $(UV) run python

# pytest configuration
PYTEST_ARGS ?= -v
COV_ARGS ?= --cov=$(PACKAGE_PATH) --cov-report=term-missing --cov-report=html

# Ruff configuration
RUFF_TARGETS ?= $(SRC_DIR) $(TESTS_DIR)

# Server logging
LOG_DIR ?= /tmp/claude-proxy
LOG_FILE ?= $(LOG_DIR)/server.log
PID_FILE ?= $(LOG_DIR)/server.pid

# ANSI color codes for help output
C_TITLE := \033[0;34m
C_CMD := \033[0;32m
C_VAR := \033[1;33m
C_SECTION := \033[0;90m
C_RESET := \033[0m

.PHONY: help
help: ## Show this help message
	@printf '$(C_TITLE)\n'
	@printf '$(C_TITLE)Claude Proxy - Available Commands$(C_RESET)\n'
	@printf '$(C_TITLE)\n'
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*?##/ { \
		if ($$1 != "help") { \
			printf "  $(C_CMD)%-20s$(C_RESET) %s\n", $$1, $$2; \
		} \
	}' $(MAKEFILE_LIST)
	@printf '$(C_SECTION)\n'
	@printf '$(C_SECTION)Configuration variables (override via CLI or env):$(C_RESET)\n'
	@printf '  $(C_VAR)HOST$(C_RESET)         Server host (default: 0.0.0.0)\n'
	@printf '  $(C_VAR)PORT$(C_RESET)         Server port (default: 8000)\n'
	@printf '  $(C_VAR)WORKERS$(C_RESET)      Number of workers (default: 4)\n'
	@printf '  $(C_VAR)RELOAD$(C_RESET)       Enable hot reload (default: true)\n'
	@printf '$(C_SECTION)\n'
	@printf '$(C_SECTION)Examples:$(C_RESET)\n'
	@printf '  make dev PORT=3000           Run on port 3000\n'
	@printf '  make run HOST=127.0.0.1       Listen on localhost only\n'
	@printf '  make test                     Run tests with coverage\n'

.PHONY: dev dev-bg run stop status logs test test-watch lint format lint-fix check install clean
.PHONY: hook-install hook-uninstall lint-all lint-modified show-config

# Development server with hot reload
dev: ## Start development server with hot reload
	@echo "Starting development server on http://$(HOST):$(PORT)"
	@echo "Press Ctrl+C to stop"
	$(UV) run uvicorn $(PACKAGE_NAME).main:app --host $(HOST) --port $(PORT) --reload

# Production server
run: ## Start production server
	@echo "Starting production server on http://$(HOST):$(PORT) with $(WORKERS) workers"
	@echo "Press Ctrl+C to stop"
	$(UV) run uvicorn $(PACKAGE_NAME).main:app --host $(HOST) --port $(PORT) --workers $(WORKERS)

# Development server in background with logging
dev-bg: ## Start dev server in background (logs to $(LOG_FILE))
	@mkdir -p $(LOG_DIR)
	@echo "Starting development server in background..."
	@echo "  Logs: $(LOG_FILE)"
	@echo "  PID:  $(PID_FILE)"
	@echo "  URL:  http://$(HOST):$(PORT)"
	@echo ""
	@echo "View logs with: make logs"
	@echo "Stop server with: make stop"
	@nohup $(UV) run uvicorn $(PACKAGE_NAME).main:app \
		--host $(HOST) --port $(PORT) --reload \
		>> $(LOG_FILE) 2>&1 & echo $$! > $(PID_FILE)
	@sleep 2
	@if [ -f $(PID_FILE) ]; then \
		echo "✅ Server started (PID: $$(cat $(PID_FILE)))"; \
	else \
		echo "❌ Failed to start server"; \
		exit 1; \
	fi

# Stop background server
stop: ## Stop the background server
	@if [ -f $(PID_FILE) ]; then \
		kill $$(cat $(PID_FILE)) 2>/dev/null || true; \
		rm -f $(PID_FILE); \
		echo "✅ Server stopped"; \
	else \
		echo "⚠️  No running server found"; \
	fi

# Check server status
status: ## Check if the server is running
	@if [ -f $(PID_FILE) ]; then \
		pid=$$(cat $(PID_FILE)); \
		if ps -p $$pid > /dev/null 2>&1; then \
			echo "✅ Server is running (PID: $$pid)"; \
			echo "   URL:  http://$(HOST):$(PORT)"; \
			echo "   Logs: $(LOG_FILE)"; \
		else \
			echo "⚠️  Server PID file exists but process not running"; \
			rm -f $(PID_FILE); \
		fi \
	else \
		echo "⚠️  Server is not running"; \
	fi

# Tail the server logs
logs: ## Tail the server logs (follow mode)
	@if [ -f $(LOG_FILE) ]; then \
		tail -f $(LOG_FILE); \
	else \
		echo "⚠️  No log file found at $(LOG_FILE)"; \
		echo "   Start the server first with: make dev-bg"; \
	fi

# Show last N lines of logs (default 50)
log-cat: ## Show all server logs
	@if [ -f $(LOG_FILE) ]; then \
		cat $(LOG_FILE); \
	else \
		echo "⚠️  No log file found at $(LOG_FILE)"; \
	fi

# Run tests
test: ## Run tests with coverage report
	@echo "Running tests with coverage..."
	$(UV) run pytest $(PYTEST_ARGS) $(COV_ARGS)

# Run tests in watch mode (requires pytest-watch or pytest-xdist)
test-watch: ## Run tests in watch mode
	@echo "Running tests in watch mode..."
	$(UV) run pytest-watch -v $(COV_ARGS) || \
	$(UV) run pytest -f -v $(COV_ARGS)

# Run linter
lint: ## Run linter (ruff check)
	@echo "Running linter..."
	$(UV) run ruff check $(RUFF_TARGETS)

# Format code
format: ## Format code with ruff and auto-fix issues
	@echo "Formatting code..."
	$(UV) run ruff format $(RUFF_TARGETS)
	@echo "Running linter with auto-fix..."
	$(UV) run ruff check --fix $(RUFF_TARGETS)

# Run linting and fix issues
lint-fix: ## Run linter with auto-fix
	@echo "Running linter with auto-fix..."
	$(UV) run ruff check --fix $(RUFF_TARGETS)

# Check code quality (lint + format check)
check: ## Run linting and format check (fails if changes needed)
	@echo "Checking code quality..."
	@$(UV) run ruff check $(RUFF_TARGETS) || \
		(echo "❌ Linting failed. Run 'make format' to fix."; exit 1)
	@$(UV) run ruff format --check $(RUFF_TARGETS) || \
		(echo "❌ Formatting check failed. Run 'make format' to fix."; exit 1)
	@echo "✅ All checks passed!"

# Install dependencies
install: ## Install all dependencies
	@echo "Installing dependencies..."
	$(UV) sync --all-extras
	@echo "✅ Dependencies installed"

# Clean cache and build artifacts
clean: ## Clean cache and build artifacts
	@echo "Cleaning cache and build artifacts..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete 2>/dev/null || true
	find . -type f -name '*.pyo' -delete 2>/dev/null || true
	find . -type d -name '*.egg-info' -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name htmlcov -exec rm -rf {} + 2>/dev/null || true
	rm -f .coverage 2>/dev/null || true
	@echo "✅ Clean complete"

# Install git pre-commit hook for automatic linting
hook-install: ## Install git pre-commit hook for auto-linting
	@echo "Installing pre-commit hook..."
	@printf '#!/bin/sh\n# Auto-lint and format on commit\n\necho "🔍 Running pre-commit checks..."\n\nmake format > /dev/null 2>&1\n\nif ! git diff --exit-code --quiet; then\n\    echo "✨ Code was auto-formatted. Please review and stage the changes."\n\    echo "💡 Run '\''git status'\'' to see what changed."\n\    echo "💡 Stage the changes with '\''git add .'\'' and commit again."\n\    exit 1\nfi\n\nif ! make lint > /dev/null 2>&1; then\n\    echo "❌ Linting errors found. Fix them or run '\''make lint-fix'\''"\n\    make lint\n\    exit 1\nfi\n\necho "✅ Pre-commit checks passed!"\n' > .git/hooks/pre-commit
	@chmod +x .git/hooks/pre-commit
	@echo "✅ Pre-commit hook installed"
	@echo "💡 Hooks will automatically lint and format code before each commit"

# Uninstall git pre-commit hook
hook-uninstall: ## Remove git pre-commit hook
	@rm -f .git/hooks/pre-commit
	@echo "✅ Pre-commit hook removed"

# Show current configuration
show-config: ## Display current configuration values
	@echo "Current Configuration:"
	@echo "  PROJECT_NAME: $(PROJECT_NAME)"
	@echo "  PACKAGE_NAME: $(PACKAGE_NAME)"
	@echo "  HOST: $(HOST)"
	@echo "  PORT: $(PORT)"
	@echo "  WORKERS: $(WORKERS)"
	@echo "  RELOAD: $(RELOAD)"
	@echo "  SRC_DIR: $(SRC_DIR)"
	@echo "  TESTS_DIR: $(TESTS_DIR)"

# Agent helper: Lint all files (for agents to run after making changes)
lint-all: ## Lint all Python files
	@echo "🔨 Running full lint on all Python files..."
	$(MAKE) format
	@echo "✅ All files linted"

# Agent helper: Lint only modified files (git status)
lint-modified: ## Lint only modified files (git status)
	@echo "🔨 Running lint on modified files..."
	./scripts/ensure_linted.sh modified
