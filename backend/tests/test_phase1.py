
import asyncio
import sqlite3
from contextlib import suppress
from typing import Any

import pytest
from cryptography.fernet import Fernet

from app.adapters.base import ExecutionLimits, SchemaInfo
from app.adapters.registry import default_registry
from app.agent.health_state import HealthQueryIntent
from app.container import Container
from app.core.config import Settings
from app.core.errors import QueryExecutionError, SecurityViolationError
from app.db.models import User, init_schema
from app.services.chat_service import CANCELLED_ANSWER, ChatService
from app.services.connection_service import ConnectionService
from app.services.session_service import SessionService


@pytest.fixture
def user_db(tmp_path) -> str:
    path = tmp_path / "shop.db"

    with sqlite3.connect(path) as conn:
        conn.executescript(
            """
            CREATE TABLE customers (
                id INTEGER PRIMARY KEY,
                name TEXT
            );

            CREATE TABLE orders (
                id INTEGER PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(id),
                total REAL
            );

            INSERT INTO customers VALUES (1, 'Ann'), (2, 'Bo');
            INSERT INTO orders VALUES (1, 1, 9.5);
            """
        )

    return f"sqlite:///{path}"


class HangingHealthLLM:
    """在分析阶段一直等待，用于测试取消任务。"""

    async def analyze_question(
        self,
        question: str,
        history: list[tuple[str, str]] | None = None,
    ) -> HealthQueryIntent:
        await asyncio.Event().wait()

        return HealthQueryIntent(
            data_types=["summary"],
            analysis_type="summary",
        )

    async def generate_answer(
        self,
        question: str,
        intent: HealthQueryIntent,
        health_data: dict[str, Any],
        history: list[tuple[str, str]] | None = None,
    ) -> str:
        return "模拟健康数据分析结果"


@pytest.fixture
def container(tmp_path) -> Container:
    settings = Settings(  # type: ignore[call-arg]
        app_database_url=f"sqlite+aiosqlite:///{tmp_path / 'app.db'}",
        db_bootstrap="create_all",
        encryption_key=Fernet.generate_key().decode(),
    )

    # 新版 ChatService 使用 health_llm。
    return Container(
        settings,
        health_llm_factory=HangingHealthLLM,
    )


async def test_schema_info_is_structured_and_renders_prompt_text(user_db):
    adapter = default_registry(ExecutionLimits()).create(user_db)

    await adapter.connect()

    try:
        info = await adapter.get_schema_info()
        text = await adapter.get_schema()
    finally:
        await adapter.close()

    assert isinstance(info, SchemaInfo)

    orders = next(
        table for table in info.tables
        if table.name == "orders"
    )

    fk = next(
        column for column in orders.columns
        if column.name == "customer_id"
    )

    assert fk.references == "customers.id"

    assert next(
        column for column in orders.columns
        if column.name == "id"
    ).primary_key

    assert (
        "TABLE orders "
        "(id INTEGER PK, customer_id INTEGER FK->customers.id, total REAL)"
        in text
    )

    assert info.to_dict()["tables"][0]["columns"][0]["name"]


async def test_query_runner_executes_and_blocks_writes(container, user_db):
    runner = container.runner

    result = await runner.run(
        "c1",
        user_db,
        "SELECT name FROM customers ORDER BY id",
    )

    assert result.rows == [["Ann"], ["Bo"]]

    with pytest.raises(SecurityViolationError):
        await runner.run(
            "c1",
            user_db,
            "DELETE FROM customers",
        )

    with pytest.raises(QueryExecutionError):
        await runner.run(
            "c1",
            user_db,
            "SELECT nope FROM customers",
        )

    await container.pool.close_all()


async def test_cancelled_run_persists_assistant_message_and_releases_slot(
    container,
    user_db,
):
    await init_schema(container.engine)

    async with container.session_factory() as db:
        # 1. 创建用户
        user = User(
            email="a@example.com",
            password_hash="x",
        )

        db.add(user)
        await db.commit()

        # 2. 创建连接
        connections = ConnectionService(
            db,
            container.cipher,
            container.policy,
            container.registry,
            container.pool,
        )

        connection = await connections.create(
            user.id,
            "shop",
            user_db,
        )

        # 3. 创建会话
        sessions = SessionService(db)

        session = await sessions.create(
            user.id,
            connection.id,
        )

        # 4. 使用新版 ChatService 构造参数
        chat = ChatService(
            container.settings,
            sessions,
            container.guard,
            container.health_llm,
            container.session_factory,
        )

        ctx = await chat.prepare(
            user.id,
            session.id,
            "slow question",
        )

        # 5. 启动 Agent 任务
        async def consume() -> None:
            async for _ in chat.stream(ctx):
                pass

        task = asyncio.create_task(consume())

        # 等待任务进入 Health Agent 分析阶段
        await asyncio.sleep(0.5)

        # 6. 主动取消任务
        task.cancel()

        with suppress(asyncio.CancelledError):
            await task

        # 7. 验证用户消息和失败的助手消息均已保存
        stored = await SessionService(db).messages(session.id)

        assert [message.role for message in stored] == [
            "user",
            "assistant",
        ]

        assert stored[1].status == "failed"
        assert stored[1].content == CANCELLED_ANSWER

        # 8. 验证并发运行槽已经释放
        # 如果之前的任务没有释放锁，这里会触发冲突异常。
        container.guard.acquire(
            session.id,
            user.id,
            connection.id,
        )

    await container.pool.close_all()
    await container.engine.dispose()
