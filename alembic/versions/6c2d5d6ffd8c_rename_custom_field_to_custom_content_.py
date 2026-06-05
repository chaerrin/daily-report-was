"""rename custom_field to custom_content with items

custom_field(field_type 디스크리미네이터) → custom_content(부모) + custom_content_item(자식)
2단 구조로 정규화. reports의 category_id/task_id FK는 custom_content_item을 참조.

Revision ID: 6c2d5d6ffd8c
Revises: 5cc5aa956c2a
Create Date: 2026-05-29 14:54:13.566340

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "6c2d5d6ffd8c"
down_revision: Union[str, None] = "5cc5aa956c2a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 0) reports 비우기 — FK가 새 테이블(custom_content_item)로 옮겨가므로 기존 행 정리.
    op.execute("DELETE FROM mdvp.reports")

    # 1) custom_content(부모) 생성
    op.create_table(
        "custom_content",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_custom_content_name"),
        schema="mdvp",
    )

    # 2) custom_content_item(자식) 생성
    op.create_table(
        "custom_content_item",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("custom_content_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("is_used", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["custom_content_id"],
            ["mdvp.custom_content.id"],
            name="fk_custom_content_item_content",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("custom_content_id", "name", name="uq_custom_content_item_content_name"),
        schema="mdvp",
    )
    op.create_index(
        "idx_custom_content_item_content_used_order",
        "custom_content_item",
        ["custom_content_id", "is_used", "display_order", "name"],
        unique=False,
        schema="mdvp",
    )

    # 3) reports FK: custom_field → custom_content_item 로 교체
    op.drop_constraint("fk_reports_category", "reports", schema="mdvp", type_="foreignkey")
    op.drop_constraint("fk_reports_task", "reports", schema="mdvp", type_="foreignkey")
    op.create_foreign_key(
        "fk_reports_category",
        "reports",
        "custom_content_item",
        ["category_id"],
        ["id"],
        source_schema="mdvp",
        referent_schema="mdvp",
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_reports_task",
        "reports",
        "custom_content_item",
        ["task_id"],
        ["id"],
        source_schema="mdvp",
        referent_schema="mdvp",
        ondelete="RESTRICT",
    )

    # 4) 옛 custom_field 제거 (참조 FK 없으므로 안전)
    op.drop_index("idx_custom_field_type_active_order", table_name="custom_field", schema="mdvp")
    op.drop_table("custom_field", schema="mdvp")


def downgrade() -> None:
    # 1) custom_field 복원 (빈 상태)
    op.create_table(
        "custom_field",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("field_type", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("extra", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("field_type", "name", name="uq_custom_field_type_name"),
        schema="mdvp",
    )
    op.create_index(
        "idx_custom_field_type_active_order",
        "custom_field",
        ["field_type", "is_active", "display_order", "name"],
        unique=False,
        schema="mdvp",
    )

    # 2) reports 비우기 (FK 되돌리기 전)
    op.execute("DELETE FROM mdvp.reports")

    # 3) reports FK 되돌리기: custom_content_item → custom_field
    op.drop_constraint("fk_reports_task", "reports", schema="mdvp", type_="foreignkey")
    op.drop_constraint("fk_reports_category", "reports", schema="mdvp", type_="foreignkey")
    op.create_foreign_key(
        "fk_reports_category",
        "reports",
        "custom_field",
        ["category_id"],
        ["id"],
        source_schema="mdvp",
        referent_schema="mdvp",
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_reports_task",
        "reports",
        "custom_field",
        ["task_id"],
        ["id"],
        source_schema="mdvp",
        referent_schema="mdvp",
        ondelete="RESTRICT",
    )

    # 4) custom_content_item / custom_content 제거
    op.drop_index(
        "idx_custom_content_item_content_used_order",
        table_name="custom_content_item",
        schema="mdvp",
    )
    op.drop_table("custom_content_item", schema="mdvp")
    op.drop_table("custom_content", schema="mdvp")
