"""mdvp.mdvp_users 읽기 모델.

이 테이블은 sync 스크립트(app/seeds/sync_mdvp_users.py)와 마이그레이션이 소유한다.
앱은 읽기 + FK 참조용으로만 사용하며, 여기서 직접 쓰지 않는다.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Integer, String, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MdvpUser(Base):
    __tablename__ = "mdvp_users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    first_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    kor_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=False), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=False), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    synced_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)

    @property
    def display_name(self) -> str:
        """UI/Excel 표시용 이름. 지금은 first_name, 추후 kor_name으로 교체 예정."""
        return self.first_name or self.email
