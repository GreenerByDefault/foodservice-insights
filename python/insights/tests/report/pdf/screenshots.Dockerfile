# The one environment that renders `__screenshots__/`. Agg rasterizes inside the Python process,
# and matplotlib's macOS and Linux builds antialias a diagonal line a shade apart, so the test runs
# here rather than on the host. `just test-screenshots` builds and runs it at `linux/arm64`, native
# on Apple Silicon and on CI's arm runner; Linux x86 renders the same pixels, but nothing relies on
# that.
#
# Not named `Dockerfile`: `.github/filters.yml` keeps those out of the `python` filter, and a
# change here must rerun `py-screenshots`.
#
# Build from the repo root: the Justfile does. No `# syntax=` line, which would cost a registry
# lookup on every run; the built-in frontend has everything this file uses.

FROM registry.access.redhat.com/ubi10/python-314-minimal:latest@sha256:0f4a6743b4ca474d54df15b37aaffa760b0f856ad44cb44d97759940c8cc1c8f AS base

FROM base AS venv
COPY --from=ghcr.io/astral-sh/uv:0.12.9@sha256:8b940d3a9d65bed080436972241af2e21c84b5e8c9193f7014ed71479ee795ff /uv /usr/bin/uv
USER 0
WORKDIR /src
COPY pyproject.toml uv.lock ./
COPY python/insights/pyproject.toml python/insights/pyproject.toml
# `uv.lock` covers every workspace member, and `--locked` fails if a member's manifest is missing.
COPY python/worker_child/pyproject.toml python/worker_child/pyproject.toml
COPY python/lab/pyproject.toml python/lab/pyproject.toml
ENV UV_PYTHON_DOWNLOADS=never UV_PROJECT_ENVIRONMENT=/opt/venv
# The package's own dependencies, then pytest from the root's dev group without the other tools.
# The package itself is not installed: the checkout is mounted at /src and put on PYTHONPATH.
RUN uv sync --locked --no-install-workspace --package gbd-foodservice-insights --python /usr/bin/python3.14 \
 && uv export --locked --only-group dev --no-emit-workspace \
      --prune ruff --prune ty --prune nbstripout --prune pytest-xdist > /tmp/pytest.txt \
 && uv pip install --python /opt/venv/bin/python --no-deps --require-hashes -r /tmp/pytest.txt

FROM base AS oxipng
# Match ci.yml's `ts-screenshots` install. UBI minimal has no tar, so Python unpacks it.
ARG OXIPNG=oxipng-10.2.0-aarch64-unknown-linux-gnu
USER 0
ADD --checksum=sha256:97d168c6c0d1dbcb36e7438eb489804748a2ba40d94fe21aa7dab7372e9efe9b \
    https://github.com/oxipng/oxipng/releases/download/v10.2.0/${OXIPNG}.tar.gz /tmp/oxipng.tar.gz
RUN python3 -c "import tarfile; \
archive = tarfile.open('/tmp/oxipng.tar.gz'); \
member = archive.getmember('${OXIPNG}/oxipng'); \
member.name = 'oxipng'; \
archive.extract(member, '/out', filter='data')"

FROM base
COPY --from=venv /opt/venv /opt/venv
COPY --from=oxipng /out/oxipng /usr/local/bin/oxipng
WORKDIR /src
# HOME and MPLCONFIGDIR are writable for whichever uid the Justfile runs as. No bytecode, so the
# mounted checkout is left as it was.
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONPATH=/src/python/insights \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/tmp \
    MPLCONFIGDIR=/tmp/matplotlib \
    PDF_SCREENSHOTS_CONTAINER=1
