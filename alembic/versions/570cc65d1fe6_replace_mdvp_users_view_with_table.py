"""replace mdvp_users view with table

Revision ID: 570cc65d1fe6
Revises: 6b9a06b0a22f
Create Date: 2026-05-29

Drops the read-only VIEW and creates a real TABLE for `mdvp.mdvp_users`.

Sync model:
- Upstream `mdvp."user"` is owned by the existing cron sync (01:00).
- A separate cron job (~01:30) runs `app/seeds/sync_mdvp_users.py` which UPSERTs
  rows from user (`email ILIKE '%@quantumx.co.kr'`, status not filtered) into
  this table. Extra columns (added later) are preserved by the UPSERT.
- Rows that disappear from the upstream filter are marked `is_archived=true`
  instead of being deleted (preserves any extra-column data).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "570cc65d1fe6"
down_revision: Union[str, None] = "6b9a06b0a22f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("DROP VIEW IF EXISTS mdvp.mdvp_users")
    op.create_table(
        "mdvp_users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("login_id", sa.String(length=255), nullable=False),
        sa.Column("first_name", sa.String(length=255), nullable=True),
        sa.Column("last_name", sa.String(length=255), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("status", sa.Boolean(), nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=True),
        sa.Column("domain_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=False), nullable=True),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=False), nullable=True),
        sa.Column(
            "is_archived",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "synced_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_mdvp_users"),
        schema="mdvp",
    )
    op.create_index("idx_mdvp_users_login_id", "mdvp_users", ["login_id"], schema="mdvp")
    op.create_index("idx_mdvp_users_email", "mdvp_users", ["email"], schema="mdvp")
    op.create_index(
        "idx_mdvp_users_active",
        "mdvp_users",
        ["is_archived", "login_id"],
        schema="mdvp",
    )


def downgrade() -> None:
    op.drop_index("idx_mdvp_users_active", table_name="mdvp_users", schema="mdvp")
    op.drop_index("idx_mdvp_users_email", table_name="mdvp_users", schema="mdvp")
    op.drop_index("idx_mdvp_users_login_id", table_name="mdvp_users", schema="mdvp")
    op.drop_table("mdvp_users", schema="mdvp")
    # 원래 view 로 복원
    op.execute(
        """
        CREATE VIEW mdvp.mdvp_users AS
        SELECT id, login_id, first_name, last_name, email, status,
               location_id, domain_id, created_at, updated_at
        FROM mdvp."user"
        WHERE status = TRUE AND location_id = 1
        """
    )
