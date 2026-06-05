"""rework: custom_field replaces categories; reports.task_id; drop user_id

Revision ID: 4178a33d5259
Revises: 9a6f774308e5
Create Date: 2026-05-28 16:57:57.371872

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "4178a33d5259"
down_revision: Union[str, None] = "9a6f774308e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 0) 기존 reports 행 정리 — task_id NOT NULL 추가 시 채울 값이 없으므로 비운다.
    #    (이 시점까지의 reports는 smoke test 데이터뿐)
    op.execute("DELETE FROM mdvp.reports")

    # 1) custom_field 신규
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

    # 2) reports 구조 변경
    op.add_column("reports", sa.Column("task_id", sa.BigInteger(), nullable=False), schema="mdvp")
    op.drop_index(op.f("idx_reports_date_user_cat"), table_name="reports", schema="mdvp")
    op.drop_index(op.f("idx_reports_user_date"), table_name="reports", schema="mdvp")
    op.create_index(
        "idx_reports_date_task_cat",
        "reports",
        ["report_date", "task_id", "category_id"],
        unique=False,
        schema="mdvp",
    )
    op.create_index(
        "idx_reports_task_date", "reports", ["task_id", "report_date"], unique=False, schema="mdvp"
    )
    # category_id FK: categories → custom_field 로 교체
    op.drop_constraint(op.f("fk_reports_category"), "reports", schema="mdvp", type_="foreignkey")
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
    # task_id FK 신규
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
    op.drop_column("reports", "user_id", schema="mdvp")

    # 3) 옛 categories 테이블 drop (이제 참조하는 FK가 없으므로 안전)
    op.drop_index("idx_categories_active_order", table_name="categories", schema="mdvp")
    op.drop_table("categories", schema="mdvp")


def downgrade() -> None:
    # 1) categories 테이블 복원 (빈 상태)
    op.create_table(
        "categories",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_categories_name"),
        schema="mdvp",
    )
    op.create_index(
        "idx_categories_active_order",
        "categories",
        ["is_active", "display_order", "name"],
        unique=False,
        schema="mdvp",
    )

    # 2) reports 데이터 비우기 (user_id 복원 시 NULL 못 들어감)
    op.execute("DELETE FROM mdvp.reports")

    # 3) reports 컬럼·FK·인덱스 되돌리기
    op.add_column("reports", sa.Column("user_id", sa.INTEGER(), nullable=False), schema="mdvp")
    op.drop_constraint("fk_reports_task", "reports", schema="mdvp", type_="foreignkey")
    op.drop_constraint("fk_reports_category", "reports", schema="mdvp", type_="foreignkey")
    op.create_foreign_key(
        op.f("fk_reports_category"),
        "reports",
        "categories",
        ["category_id"],
        ["id"],
        source_schema="mdvp",
        referent_schema="mdvp",
        ondelete="RESTRICT",
    )
    op.drop_index("idx_reports_task_date", table_name="reports", schema="mdvp")
    op.drop_index("idx_reports_date_task_cat", table_name="reports", schema="mdvp")
    op.create_index(
        op.f("idx_reports_user_date"),
        "reports",
        ["user_id", "report_date"],
        unique=False,
        schema="mdvp",
    )
    op.create_index(
        op.f("idx_reports_date_user_cat"),
        "reports",
        ["report_date", "user_id", "category_id"],
        unique=False,
        schema="mdvp",
    )
    op.drop_column("reports", "task_id", schema="mdvp")

    # 4) custom_field 제거
    op.drop_index("idx_custom_field_type_active_order", table_name="custom_field", schema="mdvp")
    op.drop_table("custom_field", schema="mdvp")
