"""SQLAlchemy 엔진·세션·Base.

호스트에 이미 설치된 PostgreSQL에 `DATABASE_URL`로 연결한다 (Docker 컨테이너 X).
우리 앱 테이블은 모두 `settings.db_schema` (기본 `mdvp`) 스키마에 만들어진다.
"""
from __future__ import annotations

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

# MetaData에 schema를 박아두면 모든 모델 Table이 해당 스키마로 묶인다.
app_metadata = MetaData(schema=settings.db_schema)


class Base(DeclarativeBase):
    """SQLAlchemy 2.x 스타일 declarative base — 모든 모델이 상속."""
    metadata = app_metadata
