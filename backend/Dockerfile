FROM docker.io/library/python:3.12-slim AS base
RUN pip install --no-cache-dir uv && apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /project
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH" PYTHONPATH=/project/packages:/project/backend OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --no-dev --frozen --no-cache
FROM base AS test
RUN uv sync --frozen --no-cache
COPY backend backend
COPY packages packages
COPY artifacts/releases artifacts/releases
FROM base AS release
COPY backend/app backend/app
COPY backend/migrations backend/migrations
COPY backend/alembic.ini backend/alembic.ini
COPY packages packages
COPY artifacts/releases artifacts/releases
USER 10001
CMD ["sh","-c","exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --no-proxy-headers"]
