# =============================================================================
# BIMv3 – Multi-stage Dockerfile (Python 3.11, slim-bookworm)
# Goals:
#   - Stage "test": includes dev/test deps for CI (pytest, etc.)
#   - Stage "final": lean runtime image (no dev deps, no compiler)
#   - Stage "ml": runtime + ML extras (torch, etc.) for worker nodes
#   - Non-root (uid:gid 1000:1000), deterministic, secure, simple
# =============================================================================

# -------------------------------
# Base (shared) — minimal runtime
# -------------------------------
FROM python:3.11-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PATH="/home/appuser/.local/bin:${PATH}"

# Non-root user to match compose user "1000:1000"
RUN groupadd -g 1000 appuser && \
    useradd -m -u 1000 -g 1000 -s /usr/sbin/nologin appuser

WORKDIR /app

# Copy requirement files early for layer caching
COPY requirements.txt /app/requirements.txt
# Optional lock (generated via pip-compile --generate-hashes)
# COPY requirements.lock /app/requirements.lock

# -------------------------------
# Builder — runtime deps + toolchain + dev/test deps
# -------------------------------
FROM base AS builder

# Toolchain only in builder
RUN apt-get update && apt-get install -y --no-install-recommends \
      gcc \
    && rm -rf /var/lib/apt/lists/*

# Install runtime deps (prefer lock if present)
RUN set -e; \
    if [ -f "/app/requirements.lock" ]; then \
        pip install --no-deps --require-hashes -r /app/requirements.lock; \
    else \
        pip install -r /app/requirements.txt; \
    fi

# Dev/test deps for CI
COPY requirements-dev.txt /app/requirements-dev.txt
RUN pip install -r /app/requirements-dev.txt

# Bring in source for tests and any build-time steps
COPY . /app
RUN chown -R 1000:1000 /app

USER 1000:1000

# -------------------------------
# Test image — used by CI to run pytest
# -------------------------------
FROM builder AS test
# No CMD; CI runs: docker run <image> pytest ...

# -------------------------------
# Final (lean runtime) — no dev deps, no compiler
# -------------------------------
FROM base AS final

# Install runtime deps again into a clean, minimal image
RUN set -e; \
    if [ -f "/app/requirements.lock" ]; then \
        pip install --no-deps --require-hashes -r /app/requirements.lock; \
    else \
        pip install -r /app/requirements.txt; \
    fi

# Copy only the application source
COPY --chown=1000:1000 . /app

USER 1000:1000
EXPOSE 8501
# No ENTRYPOINT/CMD; orchestrator or compose provides the runtime command.

# -------------------------------
# ML stage — runtime + ML extras (torch family, etc.)
# -------------------------------
FROM final AS ml

# requirements-ml.txt should live at repo root (installed only in this stage)
COPY requirements-ml.txt /app/requirements-ml.txt
RUN set -e; \
    if [ -f "/app/requirements-ml.txt" ]; then \
        pip install -r /app/requirements-ml.txt; \
    else \
        echo "requirements-ml.txt not found; ML stage expects it." >&2; exit 1; \
    fi
