"""add mdvp_users view (status=true, location_id=1)

Revision ID: 6b9a06b0a22f
Revises: 4178a33d5259
Create Date: 2026-05-29 10:10:44.724535

A standard PostgreSQL VIEW. The view reflects mdvp.user in real time:
- new active rows appear automatically
- rows that flip to status=false (or location_id != 1) disappear automatically
- column updates show up on the next SELECT
No refresh needed. Sensitive columns (login_passwd, permissions) are intentionally
excluded.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "6b9a06b0a22f"
down_revision: Union[str, None] = "4178a33d5259"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


VIEW_SQL = """
CREATE VIEW mdvp.mdvp_users AS
SELECT
    id,
    login_id,
    first_name,
    last_name,
    email,
    status,
    location_id,
    domain_id,
    created_at,
    updated_at
FROM mdvp."user"
WHERE status = TRUE AND location_id = 1
""".strip()


def upgrade() -> None:
    op.execute(VIEW_SQL)


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS mdvp.mdvp_users")
