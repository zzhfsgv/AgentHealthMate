
import logging
from datetime import date, datetime
from typing import Any

from pydantic import ValidationError

from app.agent.health_llm import HealthAgentLLM
from app.agent.health_state import HealthAgentState
from app.services.health_service import HealthService


logger = logging.getLogger(__name__)


def _serialize_records(records: list[Any]) -> list[dict]:
    """将数据库记录转换为可序列化的字典。"""

    result = []

    for record in records:
        item = {
            key: value
            for key, value in vars(record).items()
            if not key.startswith("_")
        }

        for key, value in item.items():
            if isinstance(value, (date, datetime)):
                item[key] = value.isoformat()

        result.append(item)

    return result


def _get_validation_message(exc: ValidationError) -> str:
    """将 Pydantic 校验异常转换为用户可理解的提示。"""

    errors = exc.errors()

    for error in errors:
        message = error.get("msg", "")

        if "查询开始日期不能晚于结束日期" in message:
            return (
                "查询日期范围不合理：开始日期不能晚于结束日期。"
                "请检查日期后重新提问。"
            )

    return "查询参数不符合要求，请检查问题中的日期或查询条件后重试。"


class HealthAgentNodes:
    """健康数据 Agent 的业务节点。"""

    def __init__(
        self,
        health_service: HealthService,
        llm: HealthAgentLLM,
    ) -> None:
        self.health_service = health_service
        self.llm = llm

    async def analyze(
        self,
        state: HealthAgentState,
    ) -> dict:
        """节点一：识别用户查询意图。"""

        try:
            intent = await self.llm.analyze_question(
                question=state["question"],
                history=state.get("history", []),
            )

            return {
                "intent": intent,
                "status": "analyzed",
                "error": "",
            }

        except ValidationError as exc:
            logger.warning(
                "健康数据查询意图校验失败：%s",
                exc.errors(),
            )

            return {
                "status": "failed",
                "error": _get_validation_message(exc),
            }

        except Exception:
            logger.exception("健康数据查询意图识别失败")

            return {
                "status": "failed",
                "error": "查询意图识别失败，请稍后重试。",
            }

    async def fetch(
        self,
        state: HealthAgentState,
    ) -> dict:
        """节点二：调用 HealthService 获取健康数据。"""

        try:
            user_id = state["user_id"]
            intent = state["intent"]

            start_date = intent.start_date
            end_date = intent.end_date

            # 防御性校验，避免不合理的日期范围进入数据库查询。
            if (
                start_date is not None
                and end_date is not None
                and start_date > end_date
            ):
                return {
                    "status": "failed",
                    "error": (
                        "查询日期范围不合理：开始日期不能晚于结束日期。"
                        "请检查日期后重新提问。"
                    ),
                }

            health_data: dict[str, Any] = {}

            # 查询健康数据汇总。
            if "summary" in intent.data_types:
                health_data["summary"] = (
                    await self.health_service.get_health_summary(
                        user_id=user_id,
                        start_date=start_date,
                        end_date=end_date,
                    )
                )

            # 查询睡眠记录。
            if "sleep" in intent.data_types:
                records = await self.health_service.get_sleep_records(
                    user_id=user_id,
                    start_date=start_date,
                    end_date=end_date,
                )

                health_data["sleep"] = _serialize_records(records)

            # 查询体重记录。
            if "weight" in intent.data_types:
                records = await self.health_service.get_weight_records(
                    user_id=user_id,
                    start_date=start_date,
                    end_date=end_date,
                )

                health_data["weight"] = _serialize_records(records)

            # 查询运动记录。
            if "exercise" in intent.data_types:
                records = await self.health_service.get_exercise_records(
                    user_id=user_id,
                    start_date=start_date,
                    end_date=end_date,
                )

                health_data["exercise"] = _serialize_records(records)

            # 查询心率记录。
            if "heart_rate" in intent.data_types:
                records = await self.health_service.get_heart_rate_records(
                    user_id=user_id,
                    start_date=start_date,
                    end_date=end_date,
                )

                health_data["heart_rate"] = _serialize_records(records)

            return {
                "health_data": health_data,
                "status": "fetched",
                "error": "",
            }

        except Exception:
            logger.exception("健康数据查询失败")

            return {
                "status": "failed",
                "error": "健康数据查询失败，请稍后重试。",
            }

    async def answer(
        self,
        state: HealthAgentState,
    ) -> dict:
        """节点三：根据查询结果生成回答。"""

        try:
            answer = await self.llm.generate_answer(
                question=state["question"],
                intent=state["intent"],
                health_data=state.get("health_data", {}),
                history=state.get("history", []),
            )

            return {
                "answer": answer,
                "status": "completed",
                "error": "",
            }

        except Exception:
            logger.exception("健康数据分析回答生成失败")

            return {
                "status": "failed",
                "error": "健康数据分析暂时不可用，请稍后重试。",
            }
