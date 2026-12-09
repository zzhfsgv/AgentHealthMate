
from datetime import date
from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field, model_validator


HealthDataType = Literal[
    "summary",
    "sleep",
    "weight",
    "exercise",
    "heart_rate",
]

HealthAgentStatus = Literal[
    "running",
    "analyzed",
    "fetched",
    "completed",
    "failed",
]


class HealthQueryIntent(BaseModel):
    """用户健康数据查询意图。"""

    data_types: list[HealthDataType] = Field(
        default_factory=lambda: ["summary"],
        description=(
            "需要查询的数据类型：summary、sleep、weight、"
            "exercise、heart_rate"
        ),
    )

    start_date: date | None = Field(
        default=None,
        description="查询开始日期，格式为 YYYY-MM-DD",
    )

    end_date: date | None = Field(
        default=None,
        description="查询结束日期，格式为 YYYY-MM-DD",
    )

    analysis_type: Literal["summary", "trend", "detail"] = Field(
        default="summary",
        description="分析类型：汇总、趋势或明细",
    )

    @model_validator(mode="after")
    def validate_date_range(self):
        """校验日期范围和数据类型。"""

        if (
            self.start_date is not None
            and self.end_date is not None
            and self.start_date > self.end_date
        ):
            raise ValueError("查询开始日期不能晚于结束日期")

        if not self.data_types:
            self.data_types = ["summary"]

        return self


class HealthAgentState(TypedDict, total=False):
    """健康数据 Agent 在 LangGraph 中流转的状态。"""

    user_id: str
    question: str
    history: list[tuple[str, str]]

    intent: HealthQueryIntent
    health_data: dict[str, Any]

    answer: str
    status: HealthAgentStatus
    error: str
