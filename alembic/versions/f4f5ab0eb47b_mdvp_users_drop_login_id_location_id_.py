"""mdvp_users: drop login_id, location_id, domain_id to match upstream

Revision ID: f4f5ab0eb47b
Revises: 570cc65d1fe6
Create Date: 2026-05-29

Upstream `mdvp."user"` no longer has login_id / location_id / domain_id
(the daily 01:00 sync swapped to a slimmer schema). Adjust `mdvp.mdvp_users`
columns + indexes to match what's actually available.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f4f5ab0eb47b"
down_revision: Union[str, None] = "570cc65d1fe6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index("idx_mdvp_users_active", table_name="mdvp_users", schema="mdvp")
    op.drop_index("idx_mdvp_users_login_id", table_name="mdvp_users", schema="mdvp")
    op.drop_column("mdvp_users", "login_id", schema="mdvp")
    op.drop_column("mdvp_users", "location_id", schema="mdvp")
    op.drop_column("mdvp_users", "domain_id", schema="mdvp")
    op.create_index(
        "idx_mdvp_users_active",
        "mdvp_users",
        ["is_archived", "email"],
        schema="mdvp",
    )


def downgrade() -> None:
    op.drop_index("idx_mdvp_users_active", table_name="mdvp_users", schema="mdvp")
    op.add_column(
        "mdvp_users",
        sa.Column("domain_id", sa.Integer(), nullable=True),
        schema="mdvp",
    )
    op.add_column(
        "mdvp_users",
        sa.Column("location_id", sa.Integer(), nullable=True),
        schema="mdvp",
    )
    # NOT NULL 컬럼이라 default 필요 — empty string 로 채우고 NOT NULL 만든다.
    op.add_column(
        "mdvp_users",
        sa.Column(
            "login_id",
            sa.String(length=255),
            nullable=False,
            server_default="",
        ),
        schema="mdvp",
    )
    op.create_index(
        "idx_mdvp_users_login_id", "mdvp_users", ["login_id"], schema="mdvp"
    )
    op.create_index(
        "idx_mdvp_users_active",
        "mdvp_users",
        ["is_archived", "login_id"],
        schema="mdvp",
    )
