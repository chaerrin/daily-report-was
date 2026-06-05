"""Alembic 마이그레이션 환경.

DATABASE_URL은 `.env`의 환경변수에서 주입한다 (alembic.ini에 하드코딩 X).
모델 메타데이터는 `app.database.Base.metadata`를 사용.
"""
from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

# Alembic Config object
config = context.config

# Configure logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# DATABASE_URL을 환경변수에서 주입
from dotenv import load_dotenv  # type: ignore[import-not-found]
load_dotenv()
database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("DATABASE_URL 환경변수가 필요합니다 (backend/.env 확인)")
config.set_main_option("sqlalchemy.url", database_url)

# 모델 import — 모든 모델이 Base에 등록되도록
# (/logic 단계에서 app/models/* 가 채워지면 아래 import가 메타데이터 자동 수집)
from app.config import settings  # noqa: E402
from app.database import Base  # noqa: E402
from app import models  # noqa: E402, F401

target_metadata = Base.metadata
TARGET_SCHEMA = settings.db_schema


def _externally_managed_fullnames() -> set[str]:
    """`__table_args__ = {"info": {"managed_externally": True}}` 마커가 있는 테이블 풀네임.

    이런 테이블은 운영 DB가 소유한 외부 테이블 — alembic 마이그레이션에서 절대 제외.
    """
    out: set[str] = set()
    for full_name, table in target_metadata.tables.items():
        if table.info.get("managed_externally"):
            out.add(full_name)
    return out


def _our_table_fullnames() -> set[str]:
    """우리 Base.metadata에 등록된 테이블 풀네임(`schema.tablename`) 집합 (외부 관리 제외)."""
    external = _externally_managed_fullnames()
    return set(target_metadata.tables.keys()) - external


def _include_object(obj, name, type_, reflected, compare_to):
    """autogenerate 안전 필터.

    운영 DB(mdvp)에 우리 테이블을 추가하는 구성이므로, **우리 metadata에 명시적으로
    정의되고 외부 관리 마커가 없는 테이블**만 마이그레이션 대상으로 본다. mdvp.user
    처럼 운영이 관리하는 테이블은 reflected만 되어 있거나 ORM에 매핑되어 있어도
    절대 마이그레이션 대상에서 제외된다.
    """
    ours = _our_table_fullnames()
    external = _externally_managed_fullnames()

    if type_ == "table":
        if obj.schema and obj.schema != TARGET_SCHEMA:
            return False
        full_name = f"{obj.schema}.{obj.name}" if obj.schema else obj.name
        # 외부 관리 테이블은 우리 ORM에 있더라도 무시
        if full_name in external:
            return False
        # DB에서 reflected 됐는데 우리 관리 metadata엔 없는 테이블 → 무시
        if reflected and full_name not in ours:
            return False
        return True

    # 컬럼·인덱스·제약 — 부모 테이블이 우리 관리 대상일 때만 처리
    if hasattr(obj, "table") and obj.table is not None:
        table = obj.table
        full_name = f"{table.schema}.{table.name}" if table.schema else table.name
        return full_name in ours

    return True


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        version_table_schema=TARGET_SCHEMA,
        include_object=_include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=True,
            version_table_schema=TARGET_SCHEMA,
            include_object=_include_object,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
