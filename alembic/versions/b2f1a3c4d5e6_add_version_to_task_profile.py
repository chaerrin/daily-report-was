"""add version to task_profile (optimistic lock)

Revision ID: b2f1a3c4d5e6
Revises: c7bf9de08807
Create Date: 2026-06-02

낙관적 락용 version 컬럼. 기존 행은 1로 시작.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b2f1a3c4d5e6"
down_revision: Union[str, None] = "c7bf9de08807"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "task_profile",
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        schema="mdvp",
    )


def downgrade() -> None:
    op.drop_column("task_profile", "version", schema="mdvp")
