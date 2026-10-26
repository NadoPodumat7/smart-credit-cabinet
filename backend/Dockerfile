# Один образ для api, worker и migrate. Контекст сборки — корень репозитория,
# чтобы в образ попали risk/, policy/, shared/ и data/.
FROM ghcr.io/astral-sh/uv:0.8.22 AS uv

FROM python:3.12.11-slim-bookworm

COPY --from=uv /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    PYTHONPATH=/srv/backend:/srv \
    PERSONAS_PATH=/srv/data/personas.yaml

WORKDIR /srv/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev

COPY backend/ ./
COPY risk/ /srv/risk/
COPY policy/ /srv/policy/
COPY shared/ /srv/shared/
COPY data/ /srv/data/
# Тексты причин и шагов: risk/explain.py собирает из них факты для LLM-объяснения
COPY copy/ /srv/copy/

RUN useradd --system --uid 10001 app
USER app

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
