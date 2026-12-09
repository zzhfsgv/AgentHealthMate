
import sqlite3

from sqlalchemy import create_engine
from app.db.models import Base

from app.db.migrate import upgrade_to_head


def test_migration_adopts_database_created_by_create_all(tmp_path):
    """验证 Alembic 能接管已经由 create_all 创建的数据库。"""

    path = tmp_path / "legacy.db"
    engine = create_engine(f"sqlite:///{path}")

    try:
        # 模拟旧版本：数据库已经由 SQLAlchemy 创建完整表结构。
        Base.metadata.create_all(engine)

        # 插入一条已有用户数据，验证迁移不会破坏它。
        with sqlite3.connect(path) as conn:
            conn.execute(
                """
                INSERT INTO users (
                    id,
                    email,
                    password_hash,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    "legacy-user",
                    "a@b.c",
                    "hashed-password",
                    "2026-01-01 00:00:00",
                ),
            )
            conn.commit()

        # 执行完整 Alembic 迁移链。
        upgrade_to_head(f"sqlite+aiosqlite:///{path}")

        with sqlite3.connect(path) as conn:
            # 1. 原有用户数据必须保留。
            users = conn.execute(
                "SELECT email FROM users"
            ).fetchall()

            assert users == [("a@b.c",)]

            # 2. 健康记录表必须存在。
            tables = {
                row[0]
                for row in conn.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    """
                ).fetchall()
            }

            assert {
                "exercise_records",
                "heart_rate_records",
                "sleep_records",
                "weight_records",
            }.issubset(tables)

            # 3. Alembic 应该执行到最新迁移版本。
            version = conn.execute(
                "SELECT version_num FROM alembic_version"
            ).fetchone()

            assert version == ("d67e0b0816bd",)

    finally:
        engine.dispose()
