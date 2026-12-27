# syntax=docker/dockerfile:1.7
ARG PYTHON_VERSION=3.14
ARG UV_VERSION=0.14.0
ARG MIRROR=docker.io

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv_bin

FROM ${MIRROR}/library/python:${PYTHON_VERSION}-slim AS build
WORKDIR /app
COPY --from=uv_bin /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock README.md ./
COPY masir-api/ ./masir-api/
COPY masir-planner/ ./masir-planner/

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable --all-packages

FROM ${MIRROR}/library/python:${PYTHON_VERSION}-slim AS runtime
LABEL org.opencontainers.image.source="https://github.com/resana-ai/masir" \
      org.opencontainers.image.vendor="Resana" \
      org.opencontainers.image.licenses="Proprietary"

WORKDIR /app

RUN groupadd -g 10001 app && \
    useradd -u 10001 -g 10001 -s /sbin/nologin -M app

COPY --from=build --chown=10001:10001 /app/.venv /app/.venv
COPY --chown=10001:10001 masir-api/alembic.ini ./
COPY --chown=10001:10001 masir-api/alembic/ ./alembic/
COPY --chown=10001:10001 masir-api/scripts/ ./scripts/

ENV PATH="/app/.venv/bin:$PATH" \
    ENVIRONMENT=production \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER 10001:10001

EXPOSE 8000

# No access log: calendar links and shared months are private addresses.
# One image for every process: the API by default, or `alembic upgrade head`, `masir_api.workers.relay`,
# `masir_api.workers.consumer`, `masir_api.workers.jobs`.
ENTRYPOINT ["python", "-m"]
CMD ["uvicorn", "masir_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--no-server-header"]
