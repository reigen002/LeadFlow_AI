FROM node:22-alpine AS console
WORKDIR /console
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ .
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.9.24 AS uv
FROM python:3.12-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
ENV PATH="/srv/.venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY app/ app/
COPY migrations/ migrations/
COPY prompts/ prompts/
COPY evaluation/ evaluation/
COPY alembic.ini ./
COPY --from=console /console/dist frontend/dist
CMD ["uvicorn","app.api:app","--host","0.0.0.0","--port","8000","--no-access-log"]
