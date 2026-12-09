# Python only. TypeScript has pnpm and Turbo — see docs/typescript.md.
#
# Recipe names mirror the pnpm scripts in `package.json` so the two stacks feel the same, and
# CI runs these recipes rather than its own copy of the commands.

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

# Compare every page of the customer's PDF with its screenshot. Needs Docker.
test-screenshots: (_pdf-screenshots)

# Rewrite the PDF screenshots after an intended change. Needs Docker.
screenshots-update: (_pdf-screenshots "-e" "UPDATE_SCREENSHOTS=1")

# Pixels differ by platform, so the test runs in one pinned image; see its Dockerfile's header.
#
# Untagged and run by id, for concurrent runs across worktrees: retagging frees the image a tag
# named before, even mid-run. Without provenance, a rebuild of unchanged inputs keeps its id, so
# each version of the inputs leaves one untagged image, which `docker image prune` clears.
[private]
_pdf-screenshots *docker_args:
    #!/usr/bin/env bash
    set -euo pipefail
    image=$(docker build --quiet --provenance=false --platform linux/arm64 \
        --file python/insights/tests/report/pdf/screenshots.Dockerfile .)
    docker run --rm --platform linux/arm64 --user "$(id -u):$(id -g)" \
        --volume "$PWD:/src" {{docker_args}} "$image" \
        python -m pytest -p no:cacheprovider python/insights/tests/report/pdf/test_screenshots.py

# Test the lab, which ships nothing.
test-lab:
    uv run pytest -n auto python/lab

# Overwrite the lab's cache files with the verified rows from CACHE_DB_CONNECTION_STRING.
pull-caches:
    uv run python -m gbd_foodservice_insights_lab.cache_sync
