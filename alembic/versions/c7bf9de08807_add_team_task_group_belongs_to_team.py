"""add team, task_group belongs to team

3단 계층 도입: team(색 밴드) ──< task_group("0") ──< task.
기존 task_group은 team을 group으로 잘못 넣은 seed였으므로 정리(dev)하고
team_id 컬럼을 추가한다.

Revision ID: c7bf9de08807
Revises: d5396b51bd2e
Create Date: 2026-05-29 16:34:57.026131

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c7bf9de08807'
down_revision: Union[str, None] = 'd5396b51bd2e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) team 테이블
    op.create_table(
        "team",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_team_name"),
        schema="mdvp",
    )

    # 2) 잘못 들어간 group/profile/assignee 데이터 정리 (team을 group으로 오인한 seed)
    op.execute("DELETE FROM mdvp.task_assignee")
    op.execute("DELETE FROM mdvp.task_profile")
    op.execute("DELETE FROM mdvp.task_group")

    # 3) task_group: name UNIQUE → (team_id, name) UNIQUE 로 교체, team_id 추가
    op.drop_constraint("uq_task_group_name", "task_group", schema="mdvp", type_="unique")
    op.add_column(
        "task_group",
        sa.Column("team_id", sa.BigInteger(), nullable=True),
        schema="mdvp",
    )
    op.create_foreign_key(
        "fk_task_group_team",
        "task_group",
        "team",
        ["team_id"],
        ["id"],
        source_schema="mdvp",
        referent_schema="mdvp",
        ondelete="RESTRICT",
    )
    op.create_unique_constraint(
        "uq_task_group_team_name", "task_group", ["team_id", "name"], schema="mdvp"
    )
    op.create_index(
        "idx_task_group_team_order",
        "task_group",
        ["team_id", "display_order"],
        unique=False,
        schema="mdvp",
    )


def downgrade() -> None:
    op.drop_index("idx_task_group_team_order", table_name="task_group", schema="mdvp")
    op.drop_constraint("uq_task_group_team_name", "task_group", schema="mdvp", type_="unique")
    op.drop_constraint("fk_task_group_team", "task_group", schema="mdvp", type_="foreignkey")
    op.drop_column("task_group", "team_id", schema="mdvp")
    op.create_unique_constraint("uq_task_group_name", "task_group", ["name"], schema="mdvp")

    op.drop_table("team", schema="mdvp")
