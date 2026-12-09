import asyncio
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.health_graph import build_health_graph
from app.agent.health_llm import HealthAgentLLM
from app.agent.health_state import HealthAgentState
from app.core.config import Settings
from app.schemas import MessageOut
from app.services.health_service import HealthService
from app.services.run_guard import RunGuard
from app.services.session_service import SessionService

logger = logging.getLogger("querychat.chat")

HISTORY_MESSAGES = 6
HISTORY_TEXT_CHARS = 300

CANCELLED_ANSWER = "本次请求在完成前被取消。"
HEALTH_RESOURCE_PREFIX = "health-data"


def build_history(messages: list[Any]) -> list[tuple[str, str]]:
    """构造最近的历史消息，保留 user/assistant 角色。"""

    history = []

    for message in messages:
        if message.role not in ("user", "assistant"):
            continue

        content = (message.content or "")[:HISTORY_TEXT_CHARS]
        history.append((message.role, content))

    return history


@dataclass(frozen=True)
class ChatContext:
    user_id: str
    session_id: str
    question: str
    history: list[tuple[str, str]]


class ChatService:
    """负责健康数据 Agent 的会话编排、执行、事件推送和消息持久化。"""

    def __init__(
        self,
        settings: Settings,
        sessions: SessionService,
        guard: RunGuard,
        llm: HealthAgentLLM,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        self._settings = settings
        self._sessions = sessions
        self._guard = guard
        self._llm = llm
        self._session_factory = session_factory

    async def prepare(
        self,
        user_id: str,
        session_id: str,
        question: str,
    ) -> ChatContext:
        """校验会话归属、获取历史记录并预留执行名额。"""

        session = await self._sessions.get_owned(user_id, session_id)

        history = build_history(
            await self._sessions.messages(
                session.id,
                HISTORY_MESSAGES,
            )
        )

        # 使用用户维度的资源标识，不再要求外部数据库连接。
        resource_id = f"{HEALTH_RESOURCE_PREFIX}:{user_id}"

        self._guard.acquire(
            session.id,
            user_id,
            resource_id,
        )

        try:
            await self._sessions.add_message(
                session.id,
                "user",
                question,
            )

            if session.title == "New chat":
                await self._sessions.rename(
                    session,
                    question[:60],
                )

        except Exception:
            self._guard.release(session.id)
            raise

        return ChatContext(
            user_id=user_id,
            session_id=session.id,
            question=question,
            history=history,
        )

    async def stream(
        self,
        ctx: ChatContext,
    ) -> AsyncIterator[dict[str, Any]]:
        """执行健康 Agent，并以事件形式返回执行进度。"""

        state: HealthAgentState = {
            "user_id": ctx.user_id,
            "question": ctx.question,
            "history": ctx.history,
            "status": "running",
        }

        started = time.monotonic()

        logger.info(
            "health agent run start session=%s user=%s question_chars=%d",
            ctx.session_id,
            ctx.user_id,
            len(ctx.question),
        )

        try:
            yield {
                "type": "status",
                "message": "正在分析你的问题",
            }

            try:
                # 健康数据查询使用独立数据库会话。
                # 整个 Agent 执行期间保持该会话有效。
                async with self._session_factory() as db:
                    health_service = HealthService(db)

                    graph = build_health_graph(
                        health_service=health_service,
                        llm=self._llm,
                    )

                    async with asyncio.timeout(
                        self._settings.run_deadline_seconds
                    ):
                        async for chunk in graph.astream(
                            state,
                            config={"recursion_limit": 20},
                            stream_mode="updates",
                        ):
                            for node, update in chunk.items():
                                state.update(update)

                                logger.info(
                                    "health agent node completed "
                                    "session=%s node=%s status=%s",
                                    ctx.session_id,
                                    node,
                                    state.get("status"),
                                )

                                if node == "analyze":
                                    if state.get("status") == "analyzed":
                                        yield {
                                            "type": "status",
                                            "message": "已理解查询需求，正在获取健康数据",
                                        }

                                elif node == "fetch":
                                    if state.get("status") == "fetched":
                                        yield {
                                            "type": "status",
                                            "message": "健康数据获取完成，正在生成分析结果",
                                        }

                                

            except TimeoutError:
                logger.warning(
                    "health agent timed out session=%s",
                    ctx.session_id,
                )
                state.update(
                    status="failed",
                    answer="本次请求耗时过长，已停止执行，请稍后重试。",
                )

            except asyncio.CancelledError:
                logger.info(
                    "health agent cancelled session=%s",
                    ctx.session_id,
                )
                state.update(
                    status="failed",
                    answer=CANCELLED_ANSWER,
                )
                await asyncio.shield(self._persist(ctx, state))
                raise

            except GeneratorExit:
                logger.info(
                    "health agent generator closed session=%s",
                    ctx.session_id,
                )
                state.update(
                    status="failed",
                    answer=CANCELLED_ANSWER,
                )
                await asyncio.shield(self._persist(ctx, state))
                raise

            except Exception:
                logger.exception(
                    "health agent crashed session=%s",
                    ctx.session_id,
                )
                state.update(
                    status="failed",
                    answer="健康数据分析过程中出现异常，请稍后重试。",
                )

            if state.get("status") != "completed":
                state["status"] = "failed"

            if not state.get("answer"):
                state["answer"] = (
                    state.get("error") or "暂时无法生成分析结果，请稍后重试。"
                )

            message = await self._persist(ctx, state)

            logger.info(
                "health agent run end session=%s status=%s duration_ms=%.0f",
                ctx.session_id,
                state.get("status"),
                (time.monotonic() - started) * 1000,
            )

            yield {
                "type": "done",
                "message": message,
            }

        finally:
            self._guard.release(ctx.session_id)

    async def _persist(
        self,
        ctx: ChatContext,
        state: HealthAgentState,
    ) -> dict[str, Any]:
        """将 Agent 最终回答和健康数据保存到聊天记录。"""

        status = (
            "ok"
            if state.get("status") == "completed"
            else "failed"
        )

        async with self._session_factory() as db:
            stored = await SessionService(db).add_message(
                ctx.session_id,
                "assistant",
                state.get("answer", ""),
                result_json=state.get("health_data"),
                status=status,
            )

            return MessageOut.model_validate(
                stored
            ).model_dump(mode="json")