FROM python:3.15-alpine
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /uvx /bin/
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy
WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-install-project
COPY . .
RUN uv sync --frozen
EXPOSE 8000
CMD ["sh", "-c", "{ [ \"$DB_BACKEND\" = supabase ] || uv run python -m app.cli migrate; } && uv run python -m app.cli seed && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"]
