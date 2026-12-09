
import json
import sqlite3
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient

from app.agent.health_state import HealthQueryIntent
from app.container import Container
from app.core.config import Settings
from app.main import create_app


class FakeHealthLLM:
    """Health Agent 测试模型，不请求真实 LLM API。"""

    async def analyze_question(
        self,
        question: str,
        history: list[tuple[str, str]] | None = None,
    ) -> HealthQueryIntent:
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
        return "这是模拟的个人健康数据分析结果。"


@pytest.fixture
async def client(tmp_path):
    user_db = tmp_path / "user.db"

    with sqlite3.connect(user_db) as conn:
        conn.execute("CREATE TABLE pets (name TEXT, species TEXT)")
        conn.executemany(
            "INSERT INTO pets VALUES (?, ?)",
            [
                ("a", "cat"),
                ("b", "dog"),
                ("c", "cat"),
            ],
        )

    settings = Settings(  # type: ignore[call-arg]
        app_database_url=f"sqlite+aiosqlite:///{tmp_path / 'app.db'}",
        db_bootstrap="create_all",
    )

    # 注意：新版聊天接口使用 health_llm_factory。
    app = create_app(
        Container(
            settings,
            health_llm_factory=FakeHealthLLM,
        )
    )

    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as c:
            c.user_db_url = f"sqlite:///{user_db}"  # type: ignore[attr-defined]
            yield c


async def _login(
    c: AsyncClient,
    email: str = "a@example.com",
) -> None:
    response = await c.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "password123",
        },
    )
    assert response.status_code == 201


async def test_requires_auth(client):
    response = await client.get("/api/sessions")
    assert response.status_code == 401


async def test_full_flow_with_self_correction_and_isolation(client):
    """验证 Health Agent 聊天流程、消息持久化、导出和用户隔离。"""

    await _login(client)

    # 1. 创建数据库连接
    conn = await client.post(
        "/api/connections",
        json={
            "name": "pets",
            "url": client.user_db_url,
        },
    )

    assert conn.status_code == 201
    assert "url" not in conn.json()

    # 2. 创建会话
    session_response = await client.post(
        "/api/sessions",
        json={
            "connection_id": conn.json()["id"],
        },
    )

    assert session_response.status_code == 201
    session = session_response.json()

    # 3. 调用 Health Agent
    response = await client.post(
        f"/api/sessions/{session['id']}/chat",
        json={
            "question": "分析一下我的健康数据",
        },
    )

    assert response.status_code == 200

    events = [
        json.loads(line[6:])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]

    types = [event["type"] for event in events]

    # Health Agent 的流程是 analyze -> fetch -> answer。
    # 不再使用旧 SQL Agent 的 attempt_failed / retrying 事件断言。
    assert types[-1] == "done"
    assert types.count("status") >= 3

    final = events[-1]["message"]
    assert final["content"]
    assert "模拟" in final["content"]

    # 4. 检查消息是否持久化
    detail_response = await client.get(
        f"/api/sessions/{session['id']}"
    )

    assert detail_response.status_code == 200

    detail = detail_response.json()
    messages = detail["messages"]

    assert [message["role"] for message in messages] == [
        "user",
        "assistant",
    ]
    assert messages[1]["content"]

    # 5. 导出助手消息
    assistant_id = messages[1]["id"]

    export = await client.get(
        f"/api/sessions/{session['id']}/messages/"
        f"{assistant_id}/export?format=csv"
    )

    assert export.status_code == 200
    assert "attachment" in export.headers["content-disposition"]

    # 6. 不支持的导出格式应返回 400
    unsupported = await client.get(
        f"/api/sessions/{session['id']}/messages/"
        f"{assistant_id}/export?format=xlsx"
    )

    assert unsupported.status_code == 400

    # 7. 用户消息不能作为分析结果导出
    user_id = messages[0]["id"]

    user_export = await client.get(
        f"/api/sessions/{session['id']}/messages/"
        f"{user_id}/export"
    )

    assert user_export.status_code == 404

    # 8. Schema 接口仍然正常
    schema = await client.get(
        f"/api/connections/{conn.json()['id']}/schema"
    )

    assert schema.status_code == 200
    assert schema.json()["tables"][0]["name"] == "pets"

    # 9. 其他用户不能访问当前用户的会话
    other = AsyncClient(
        transport=client._transport,
        base_url="http://test",
    )

    try:
        await _login(other, "b@example.com")

        other_response = await other.get(
            f"/api/sessions/{session['id']}"
        )

        assert other_response.status_code == 404
    finally:
        await other.aclose()


async def test_rejects_vector_store_url(client):
    await _login(client)

    response = await client.post(
        "/api/connections/test",
        json={
            "url": "qdrant://host/collection",
        },
    )

    assert response.status_code == 400
