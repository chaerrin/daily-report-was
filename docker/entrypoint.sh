#!/usr/bin/env bash
set -euo pipefail

# 운영에서 DB 마이그레이션 자동 적용 (RUN_MIGRATIONS=0 으로 비활성화 가능)
if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
  echo "[entrypoint] alembic upgrade head"
  alembic upgrade head
fi

echo "[entrypoint] starting: $*"
exec "$@"
