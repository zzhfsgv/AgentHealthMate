
"""add health records

Revision ID: 842c13cbcdcc
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op


revision = "842c13cbcdcc"
down_revision = "0001"
branch_labels = None
depends_on = None


def _table_exists(table_name: str) -> bool:
    """检查数据表是否已经存在。"""
    inspector = sa.inspect(op.get_bind())
    return table_name in inspector.get_table_names()


def _index_exists(table_name: str, index_name: str) -> bool:
    """检查指定索引是否已经存在。"""
    inspector = sa.inspect(op.get_bind())

    if not _table_exists(table_name):
        return False

    indexes = inspector.get_indexes(table_name)
    return any(index["name"] == index_name for index in indexes)


def _create_index_if_missing(
    table_name: str,
    index_name: str,
    columns: list[str],
) -> None:
    """仅在索引不存在时创建索引。"""
    if not _index_exists(table_name, index_name):
        op.create_index(
            index_name,
            table_name,
            columns,
            unique=False,
        )


def upgrade() -> None:
    # 1. 运动记录表
    if not _table_exists("exercise_records"):
        op.create_table(
            "exercise_records",
            sa.Column("id", sa.String(length=32), nullable=False),
            sa.Column("user_id", sa.String(length=32), nullable=False),
            sa.Column("exercise_type", sa.String(length=50), nullable=False),
            sa.Column("duration_minutes", sa.Integer(), nullable=False),
            sa.Column("calories", sa.Float(), nullable=True),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )

    _create_index_if_missing(
        "exercise_records",
        "ix_exercise_records_recorded_at",
        ["recorded_at"],
    )
    _create_index_if_missing(
        "exercise_records",
        "ix_exercise_records_user_id",
        ["user_id"],
    )

    # 2. 心率记录表
    if not _table_exists("heart_rate_records"):
        op.create_table(
            "heart_rate_records",
            sa.Column("id", sa.String(length=32), nullable=False),
            sa.Column("user_id", sa.String(length=32), nullable=False),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("heart_rate", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )

    _create_index_if_missing(
        "heart_rate_records",
        "ix_heart_rate_records_recorded_at",
        ["recorded_at"],
    )
    _create_index_if_missing(
        "heart_rate_records",
        "ix_heart_rate_records_user_id",
        ["user_id"],
    )

    # 3. 睡眠记录表
    if not _table_exists("sleep_records"):
        op.create_table(
            "sleep_records",
            sa.Column("id", sa.String(length=32), nullable=False),
            sa.Column("user_id", sa.String(length=32), nullable=False),
            sa.Column("sleep_date", sa.Date(), nullable=False),
            sa.Column("duration_hours", sa.Float(), nullable=False),
            sa.Column("quality", sa.String(length=20), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )

    _create_index_if_missing(
        "sleep_records",
        "ix_sleep_records_sleep_date",
        ["sleep_date"],
    )
    _create_index_if_missing(
        "sleep_records",
        "ix_sleep_records_user_id",
        ["user_id"],
    )

    # 4. 体重记录表
    if not _table_exists("weight_records"):
        op.create_table(
            "weight_records",
            sa.Column("id", sa.String(length=32), nullable=False),
            sa.Column("user_id", sa.String(length=32), nullable=False),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("weight_kg", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )

    _create_index_if_missing(
        "weight_records",
        "ix_weight_records_recorded_at",
        ["recorded_at"],
    )
    _create_index_if_missing(
        "weight_records",
        "ix_weight_records_user_id",
        ["user_id"],
    )


def downgrade() -> None:
    # 采用非破坏性降级策略：
    # 这些表可能在 Alembic 迁移之前就由 Base.metadata.create_all 创建。
    # 无法仅凭当前迁移记录判断表的所有权，因此不自动删除表和数据。
    pass
