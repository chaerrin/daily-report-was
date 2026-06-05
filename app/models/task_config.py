"""업무(task) 구성 — team / group("0") / 프로필(S.LSI TL·TS Leader) / 담당자.

사내 Excel 양식의 3단 계층을 표현한다:
  team(색 밴드) ──< task_group("0" 컬럼) ──< task_profile(task 1:1)
  task_profile >── mdvp_users(ts_leader)
  custom_content_item(task) ──< task_assignee >── mdvp_users

- team   : "Commercial SW Development" 등 (색 밴드 + 합계 행)
- group  : "Modem Evaluation" 등 ("0" 컬럼), team에 소속
- task   : custom_content_item(content='task'). task_profile이 1:1 메타(group/리더),
           task_assignee가 task↔담당자 M:N.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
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


class Team(Base):
    """Excel 색 밴드 (예: 'Commercial SW Development'). 최상위 그룹. 편집 가능."""

    __tablename__ = "team"
    __table_args__ = (
        UniqueConstraint("name", name="uq_team_name"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )


class TaskGroup(Base):
    """Excel "0" 컬럼 (예: 'Modem Evaluation'). team에 소속. 편집 가능."""

    __tablename__ = "task_group"
    __table_args__ = (
        UniqueConstraint("team_id", "name", name="uq_task_group_team_name"),
        Index("idx_task_group_team_order", "team_id", "display_order"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    team_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("team.id", name="fk_task_group_team", ondelete="RESTRICT"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    team: Mapped["Team | None"] = relationship()


class TaskProfile(Base):
    """task(custom_content_item) 1:1 메타 — 밴드 / S.LSI TL / TS Leader."""

    __tablename__ = "task_profile"
    __table_args__ = (
        Index("idx_task_profile_group_order", "task_group_id", "display_order"),
    )

    # task 항목과 1:1 — PK = FK
    task_item_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("custom_content_item.id", name="fk_task_profile_item", ondelete="CASCADE"),
        primary_key=True,
    )
    task_group_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("task_group.id", name="fk_task_profile_group", ondelete="RESTRICT"),
        nullable=True,
    )
    slsi_tl: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ts_leader_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("mdvp_users.id", name="fk_task_profile_ts_leader", ondelete="SET NULL"),
        nullable=True,
    )
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    # 낙관적 락 — 저장할 때마다 +1. (담당자 전체 교체도 이 행을 갱신하므로 묶음 버전으로 사용)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    group: Mapped["TaskGroup | None"] = relationship()
    ts_leader = relationship("MdvpUser")


class TaskAssignee(Base):
    """task ↔ 담당자(mdvp_users) M:N."""

    __tablename__ = "task_assignee"

    task_item_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("custom_content_item.id", name="fk_task_assignee_item", ondelete="CASCADE"),
        primary_key=True,
    )
    mdvp_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("mdvp_users.id", name="fk_task_assignee_user", ondelete="CASCADE"),
        primary_key=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    user = relationship("MdvpUser")
