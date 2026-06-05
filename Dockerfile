# syntax=docker/dockerfile:1
# ── Daily Report WAS (FastAPI/uvicorn) ───────────────────────────────
FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# 빌드 의존성 (psycopg2-binary는 휠로 설치되지만 일부 환경 대비 최소 설치)
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# 의존성 레이어 캐시: pyproject 먼저 복사 후 설치
COPY pyproject.toml ./
COPY app ./app
RUN pip install .

# 나머지 소스 (마이그레이션 등)
COPY alembic.ini ./
COPY alembic ./alembic
COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

EXPOSE 8000

# 컨테이너 헬스체크 — /api/health
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/health || exit 1

# entrypoint: alembic upgrade 후 uvicorn 기동
ENTRYPOINT ["entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
