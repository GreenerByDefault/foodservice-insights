# Python only. TypeScript has pnpm and Turbo — see docs/typescript.md.
#
# Recipe names mirror the pnpm scripts in `package.json` so the two stacks feel the same, and
# CI runs these recipes rather than its own copy of the commands.

pdf_screenshots := "python/insights/tests/report/pdf/__screenshots__"

# List the recipes.
default:
    @just --list --unsorted

# Install every workspace member and the dev tools into .venv.
sync:
    uv sync --all-packages

# Lint, and check formatting.
lint:
    uv run ruff check .
    uv run ruff format --check .
    git ls-files -z '*.ipynb' | xargs -0 -r uv run nbstripout --verify
    python3 scripts/ci/check_doc_links.py

# Format, and apply every fix ruff can make.
fmt:
    uv run ruff format .
    uv run ruff check --fix .
    git ls-files -z '*.ipynb' | xargs -0 -r uv run nbstripout

# Typecheck.
check:
    uv run ty check python scripts

# Test everything we ship.
test:
    uv run pytest -n auto python/insights python/worker_child scripts

# Rewrite the PDF screenshots after an intended change, then shrink the ones that changed.
screenshots-update:
    UPDATE_SCREENSHOTS=1 uv run pytest python/insights/tests/report/pdf/test_screenshots.py
    { git diff -z --name-only --diff-filter=d HEAD -- {{pdf_screenshots}}; \
      git ls-files -z --others --exclude-standard -- {{pdf_screenshots}}; } \
      | xargs -0 -r oxipng --opt max --strip safe

# Test the lab, which ships nothing.
test-lab:
    uv run pytest -n auto python/lab

# Overwrite the lab's cache files with the verified rows from CACHE_DB_CONNECTION_STRING.
pull-caches:
    uv run python -m gbd_foodservice_insights_lab.cache_sync
