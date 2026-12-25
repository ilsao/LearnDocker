UV := uv run --locked
PORT ?= 4173

.PHONY: check build serve browser integration hooks
check: build
	$(UV) ruff check .
	$(UV) ruff format --check .
	$(UV) python scripts/policy.py checkout
	$(UV) python -m unittest discover -v

build:
	$(UV) python -m website.build

serve: build
	$(UV) python -m http.server $(PORT) --bind 127.0.0.1 --directory dist

browser: build
	$(UV) python -m unittest tests.browser -v

integration:
	$(UV) python -m unittest tests.integration -v

hooks:
	@case "$$(git config --get core.hooksPath)" in \
	  ""|.githooks) git config --local core.hooksPath .githooks ;; \
	  *) echo "An existing hooksPath must be reviewed before switching." >&2; exit 1 ;; \
	esac
