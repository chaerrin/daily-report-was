"""FastAPI 공용 의존성."""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy.orm import Session

from app.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """요청 스코프 DB 세션. 라우터에서 `Depends(get_db)`로 사용."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
