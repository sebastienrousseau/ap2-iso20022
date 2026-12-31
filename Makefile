# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT

.PHONY: help install dev test lint format type-check security file-length clean examples demo check man man-check install-man uninstall-man

PYTHON ?= python3
POETRY ?= poetry

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	$(POETRY) install --only main

dev: ## Install all dependencies (including dev)
	$(POETRY) install --extras oracle

test: ## Run tests
	$(POETRY) run pytest tests/ -v

lint: ## Run linters (ruff + black check)
	$(POETRY) run ruff check ap2_iso20022/ tests/ fuzz/
	$(POETRY) run black --check ap2_iso20022/ tests/ fuzz/

format: ## Auto-format code (ruff fix + black)
	$(POETRY) run ruff check --fix ap2_iso20022/ tests/ fuzz/
	$(POETRY) run black ap2_iso20022/ tests/ fuzz/

type-check: ## Run mypy type checking
	$(POETRY) run mypy ap2_iso20022/

security: ## Run security scan (bandit)
	$(POETRY) run bandit -r ap2_iso20022/ -c pyproject.toml 2>/dev/null || \
		$(POETRY) run bandit -r ap2_iso20022/ -ll

# The manual page: the options come from the argument parser, the rest from
# man/ap2-iso20022-mcp.include. Nobody edits the page itself.
PROG := ap2-iso20022-mcp
VERSION := $(shell sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
BUILD ?= build
MAN_PYTHON ?= $(POETRY) run python
MANPAGE := $(BUILD)/man/$(PROG).1
PREFIX ?= /usr/local
MANDIR ?= $(PREFIX)/share/man/man1

man: ## Build the manual page from the argument parser
	@mkdir -p $(dir $(MANPAGE))
	COLUMNS=80 $(MAN_PYTHON) -c 'from argparse_manpage.cli import main; main()' \
		--module ap2_iso20022.server --function build_parser \
		--prog $(PROG) --project-name $(PROG) --version $(VERSION) \
		--description "MCP server from agent payment mandates to ISO 20022" \
		--manual-title "$(PROG) manual" --author "Sebastien Rousseau" \
		--url https://github.com/sebastienrousseau/ap2-iso20022 \
		--include man/$(PROG).include --output $(MANPAGE)

man-check: man ## Fail when man has anything to say about the page
	@out=$$(man --warnings -E UTF-8 -l -Tutf8 -Z $(MANPAGE) 2>&1 >/dev/null) \
		&& test -z "$$out" || { echo "$$out" >&2; exit 1; }

install-man: man ## Install the manual page under DESTDIR/PREFIX
	install -d $(DESTDIR)$(MANDIR)
	install -m 644 $(MANPAGE) $(DESTDIR)$(MANDIR)/$(PROG).1

uninstall-man: ## Remove the manual page from DESTDIR/PREFIX
	rm -f $(DESTDIR)$(MANDIR)/$(PROG).1

clean: ## Remove build artifacts and caches
	rm -rf build/ dist/ *.egg-info .eggs/
	rm -rf .pytest_cache/ .mypy_cache/ .ruff_cache/ htmlcov/
	rm -rf coverage.xml .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete 2>/dev/null || true

file-length: ## Fail on any tracked .py file over 500 lines
	$(PYTHON) scripts/check_file_length.py

examples: ## Verify example scripts run
	$(POETRY) run python examples/01_ap2_to_pain001.py
	$(POETRY) run python examples/02_x402_to_pacs008.py
	$(POETRY) run python examples/03_guardrails.py

demo: ## Render the README demo GIF with VHS
	vhs .github/demo.tape

check: lint type-check test examples file-length man-check ## Run all gates: lint + type-check + test + examples + file length
