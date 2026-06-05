"""mdvp_users: add kor_name

Revision ID: 5cc5aa956c2a
Revises: f4f5ab0eb47b
Create Date: 2026-05-29

Adds `kor_name` (Korean display name) — our app-managed column that the
upstream `mdvp."user"` does not provide. The sync script's UPSERT only SETs
the columns it lists explicitly, so kor_name is preserved across runs.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5cc5aa956c2a"
down_revision: Union[str, None] = "f4f5ab0eb47b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "mdvp_users",
        sa.Column("kor_name", sa.String(length=50), nullable=True),
        schema="mdvp",
    )


def downgrade() -> None:
    op.drop_column("mdvp_users", "kor_name", schema="mdvp")
