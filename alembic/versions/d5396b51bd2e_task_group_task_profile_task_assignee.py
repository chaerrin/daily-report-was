"""task_group, task_profile, task_assignee

사내 Excel 양식의 행 구조 구현:
- task_group: 밴드 "0" 마스터 (편집 가능)
- task_profile: task(custom_content_item) 1:1 메타 — 밴드 / S.LSI TL / TS Leader
- task_assignee: task ↔ 담당자(mdvp_users) M:N

Revision ID: d5396b51bd2e
Revises: 6c2d5d6ffd8c
Create Date: 2026-05-29 16:00:25.186975

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd5396b51bd2e'
down_revision: Union[str, None] = '6c2d5d6ffd8c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) task_group — 밴드 마스터
    op.create_table(
        "task_group",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_task_group_name"),
        schema="mdvp",
    )

    # 2) task_profile — task 1:1 메타
    op.create_table(
        "task_profile",
        sa.Column("task_item_id", sa.BigInteger(), nullable=False),
        sa.Column("task_group_id", sa.BigInteger(), nullable=True),
        sa.Column("slsi_tl", sa.String(length=100), nullable=True),
        sa.Column("ts_leader_user_id", sa.Integer(), nullable=True),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["task_item_id"], ["mdvp.custom_content_item.id"],
            name="fk_task_profile_item", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["task_group_id"], ["mdvp.task_group.id"],
            name="fk_task_profile_group", ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ts_leader_user_id"], ["mdvp.mdvp_users.id"],
            name="fk_task_profile_ts_leader", ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("task_item_id"),
        schema="mdvp",
    )
    op.create_index(
        "idx_task_profile_group_order",
        "task_profile",
        ["task_group_id", "display_order"],
        unique=False,
        schema="mdvp",
    )

    # 3) task_assignee — task ↔ 담당자 M:N
    op.create_table(
        "task_assignee",
        sa.Column("task_item_id", sa.BigInteger(), nullable=False),
        sa.Column("mdvp_user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["task_item_id"], ["mdvp.custom_content_item.id"],
            name="fk_task_assignee_item", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["mdvp_user_id"], ["mdvp.mdvp_users.id"],
            name="fk_task_assignee_user", ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("task_item_id", "mdvp_user_id"),
        schema="mdvp",
    )


def downgrade() -> None:
    op.drop_table("task_assignee", schema="mdvp")
    op.drop_index("idx_task_profile_group_order", table_name="task_profile", schema="mdvp")
    op.drop_table("task_profile", schema="mdvp")
    op.drop_table("task_group", schema="mdvp")
