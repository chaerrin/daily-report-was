"""커스텀 콘텐츠 마스터 — 부모(custom_content) / 자식(custom_content_item) 2단 구조.

`custom_content`는 콘텐츠 종류를 정의한다 (예: 'category', 'task').
`custom_content_item`은 각 콘텐츠의 실제 항목 리스트를 담는다.
같은 부모(`custom_content_id`) 안에서 `name`은 UNIQUE.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    ForeignKey,
    Index,
    Integer,
    String,
    TIMESTAMP,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class CustomContent(Base):
    __tablename__ = "custom_content"
    __table_args__ = (
        UniqueConstraint("name", name="uq_custom_content_name"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    items: Mapped[list["CustomContentItem"]] = relationship(
        back_populates="content",
        cascade="all, delete-orphan",
    )


class CustomContentItem(Base):
    __tablename__ = "custom_content_item"
    __table_args__ = (
        UniqueConstraint(
            "custom_content_id", "name", name="uq_custom_content_item_content_name"
        ),
        Index(
            "idx_custom_content_item_content_used_order",
            "custom_content_id",
            "is_used",
            "display_order",
            "name",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    custom_content_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("custom_content.id", name="fk_custom_content_item_content", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    content: Mapped["CustomContent"] = relationship(back_populates="items")
