"""보고서 본체 — (날짜, 업무, 카테고리, 멀티라인 설명).

`category_id`와 `task_id` 모두 `mdvp.custom_content_item`을 참조한다.
어느 콘텐츠('category' / 'task')의 항목인지에 대한 무결성은
DB가 아니라 서비스 레이어에서 검증.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    TIMESTAMP,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.custom_content import CustomContentItem


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint(
            "length(btrim(description)) > 0", name="ck_reports_description_nonblank"
        ),
        Index(
            "idx_reports_date_task_cat",
            "report_date",
            "task_id",
            "category_id",
        ),
        Index("idx_reports_task_date", "task_id", "report_date"),
        Index("idx_reports_category_date", "category_id", "report_date"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    report_date: Mapped[date] = mapped_column(Date, nullable=False)
    category_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("custom_content_item.id", name="fk_reports_category", ondelete="RESTRICT"),
        nullable=False,
    )
    task_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("custom_content_item.id", name="fk_reports_task", ondelete="RESTRICT"),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    category: Mapped["CustomContentItem"] = relationship(foreign_keys=[category_id])
    task: Mapped["CustomContentItem"] = relationship(foreign_keys=[task_id])
