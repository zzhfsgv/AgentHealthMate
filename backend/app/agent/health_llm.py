
import json
import re
from datetime import date, timedelta
from typing import Any

from langchain_openai import ChatOpenAI

from app.agent.health_state import HealthQueryIntent


class HealthAgentLLM:
    """个人健康数据分析 Agent 的大模型封装。"""

    def __init__(
        self,
        api_key: str,
        model: str = "deepseek-chat",
        timeout: int = 30,
        base_url: str | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("未配置大模型 API Key")

        self.model = ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=0.2,
            timeout=timeout,
            max_retries=2,
        )

        self.intent_model = self.model.bind(
            response_format={"type": "json_object"}
        )

    @staticmethod
    def _build_history(
        history: list[tuple[str, str]] | None,
    ) -> str:
        if not history:
            return "暂无历史对话"

        lines = []

        for role, content in history[-10:]:
            role_name = "用户" if role in ("human", "user") else "助手"
            lines.append(f"{role_name}：{content}")

        return "\n".join(lines)

    @staticmethod
    def _normalize_data_types(result: dict[str, Any]) -> list[str]:
        allowed_types = {
            "summary",
            "sleep",
            "weight",
            "exercise",
            "heart_rate",
        }

        type_mapping = {
            "睡眠": "sleep",
            "睡眠数据": "sleep",
            "体重": "weight",
            "体重数据": "weight",
            "运动": "exercise",
            "运动数据": "exercise",
            "心率": "heart_rate",
            "心率数据": "heart_rate",
            "整体": "summary",
            "综合": "summary",
            "全部": "summary",
            "summary": "summary",
            "sleep": "sleep",
            "weight": "weight",
            "exercise": "exercise",
            "heart_rate": "heart_rate",
        }

        raw_types = result.get("data_types")

        if raw_types is None:
            raw_types = result.get("data_type")

        if isinstance(raw_types, str):
            raw_types = [raw_types]

        if not isinstance(raw_types, list):
            raw_types = ["summary"]

        data_types = []

        for item in raw_types:
            if not isinstance(item, str):
                continue

            normalized = type_mapping.get(item.strip())

            if normalized and normalized in allowed_types:
                if normalized not in data_types:
                    data_types.append(normalized)

        if not data_types:
            data_types = ["summary"]

        if len(data_types) > 1 and "summary" in data_types:
            data_types.remove("summary")

        return data_types

    @staticmethod
    def _normalize_analysis_type(result: dict[str, Any]) -> str:
        raw_type = result.get("analysis_type", "summary")

        if not isinstance(raw_type, str):
            return "summary"

        value = raw_type.strip().lower()

        if "trend" in value or "趋势" in value:
            return "trend"

        if (
            "detail" in value
            or "明细" in value
            or "详细" in value
        ):
            return "detail"

        return "summary"

    @staticmethod
    def _normalize_dates(
        result: dict[str, Any],
    ) -> tuple[date | None, date | None]:
        time_range = result.get("time_range")

        if not isinstance(time_range, dict):
            time_range = {}

        raw_start = (
            result.get("start_date")
            or time_range.get("start_date")
        )

        raw_end = (
            result.get("end_date")
            or time_range.get("end_date")
        )

        def parse_date(value: Any) -> date | None:
            if value is None or value == "":
                return None

            if isinstance(value, date):
                return value

            if isinstance(value, str):
                try:
                    return date.fromisoformat(value[:10])
                except ValueError:
                    return None

            return None

        return parse_date(raw_start), parse_date(raw_end)

    @classmethod
    def _normalize_intent(
        cls,
        result: dict[str, Any],
    ) -> HealthQueryIntent:
        data_types = cls._normalize_data_types(result)
        analysis_type = cls._normalize_analysis_type(result)
        start_date, end_date = cls._normalize_dates(result)

        return HealthQueryIntent.model_validate(
            {
                "data_types": data_types,
                "start_date": start_date,
                "end_date": end_date,
                "analysis_type": analysis_type,
            }
        )

    @staticmethod
    def _correct_explicit_intent(
        question: str,
        intent: HealthQueryIntent,
    ) -> HealthQueryIntent:
        mappings = {
            "sleep": r"睡眠|入睡|睡觉|睡眠时长|睡眠质量",
            "weight": r"体重|体重变化|体重趋势|体重记录",
            "exercise": r"运动|锻炼|健身|跑步|步行|运动时长|消耗热量",
            "heart_rate": r"心率|心跳|静息心率|心率变化",
        }

        detected_types = [
            data_type
            for data_type, pattern in mappings.items()
            if re.search(pattern, question, re.IGNORECASE)
        ]

        if not detected_types:
            return intent

        return intent.model_copy(
            update={"data_types": detected_types}
        )

    @staticmethod
    def _correct_explicit_date(
        question: str,
        intent: HealthQueryIntent,
    ) -> HealthQueryIntent:
        today = date.today()

        match = re.search(r"最近\s*(\d+)\s*天", question)

        if match:
            days = int(match.group(1))

            if days > 0:
                return intent.model_copy(
                    update={
                        "start_date": today - timedelta(days=days - 1),
                        "end_date": today,
                    }
                )

        if re.search(r"最近一周|近一周|过去一周", question):
            return intent.model_copy(
                update={
                    "start_date": today - timedelta(days=6),
                    "end_date": today,
                }
            )

        if re.search(r"最近一个月|近一个月|过去一个月", question):
            return intent.model_copy(
                update={
                    "start_date": today - timedelta(days=29),
                    "end_date": today,
                }
            )

        if re.search(r"最近三个月|近三个月|过去三个月", question):
            return intent.model_copy(
                update={
                    "start_date": today - timedelta(days=89),
                    "end_date": today,
                }
            )

        return intent

    async def analyze_question(
        self,
        question: str,
        history: list[tuple[str, str]] | None = None,
    ) -> HealthQueryIntent:
        today = date.today()

        system_prompt = f"""
你是一个个人健康数据分析 Agent 的意图识别模块。

当前日期：{today.isoformat()}

提取以下信息：

data_types：只能从以下值选择：
summary、sleep、weight、exercise、heart_rate。

start_date：开始日期，格式 YYYY-MM-DD。
end_date：结束日期，格式 YYYY-MM-DD。
analysis_type：只能是 summary、trend、detail。

规则：
1. 最近 N 天包含今天在内的 N 天。
2. 最近一周是最近 7 天。
3. 最近一个月是最近 30 天。
4. 未指定日期时，日期字段返回 null。
5. 睡眠对应 sleep，体重对应 weight，运动对应 exercise，心率对应 heart_rate。
6. 趋势、变化、走势对应 trend。
7. 明细、详细记录对应 detail。
8. 普通概况对应 summary。

必须只返回 JSON，不要输出 Markdown。

格式：
{{
  "data_types": ["sleep"],
  "start_date": null,
  "end_date": null,
  "analysis_type": "summary"
}}
"""

        history_text = self._build_history(history)

        messages = [
            ("system", system_prompt),
            (
                "human",
                f"""
历史对话：
{history_text}

当前用户问题：
{question}

请返回 JSON。
""",
            ),
        ]

        response = await self.intent_model.ainvoke(messages)
        content = response.content

        if isinstance(content, list):
            text_parts = []

            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and item.get("text"):
                    text_parts.append(item["text"])

            content = "\n".join(text_parts)

        if not isinstance(content, str):
            raise ValueError(f"模型返回内容格式异常：{content!r}")

        content = content.strip()
        content = re.sub(
            r"^```(?:json)?\s*",
            "",
            content,
            flags=re.IGNORECASE,
        )
        content = re.sub(r"\s*```$", "", content)

        try:
            result = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"模型返回的意图不是合法 JSON：{content}"
            ) from exc

        if not isinstance(result, dict):
            raise ValueError("模型返回的意图必须是 JSON 对象")

        intent = self._normalize_intent(result)
        intent = self._correct_explicit_intent(question, intent)
        intent = self._correct_explicit_date(question, intent)

        return intent



    async def generate_answer(
        self,
        question: str,
        intent: HealthQueryIntent,
        health_data: dict[str, Any],
        history: list[tuple[str, str]] | None = None,
    ) -> str:
        """根据用户问题、查询意图和健康数据生成分析结果。"""

        history_text = self._build_history(history)

        intent_data = intent.model_dump(mode="json")

        system_prompt = """
你是一个个人健康数据分析助手。

你的任务是根据用户提供的健康记录和查询结果，生成清晰、准确的分析回答。

回答要求：
1. 只能依据提供的健康数据回答，不得编造数据。
2. 根据查询意图选择合适的分析方式。
3. 如果是 summary，提供整体数据概况。
4. 如果是 trend，分析数据随时间的变化趋势。
5. 如果是 detail，展示具体记录或明细。
6. 没有查询到数据时，明确告知用户目前没有相关记录。
7. 数据不足以支持结论时，不要强行推断。
8. 不要将相关性描述为因果关系。
9. 不进行疾病诊断，不提供治疗方案。
10. 可以给出一般性的健康管理建议，但必须明确仅供参考。
11. 使用中文回答，结构清晰，适当使用标题和列表。
"""

        messages = [
            ("system", system_prompt),
            (
                "human",
                f"""
历史对话：
{history_text}

用户问题：
{question}

本次查询意图：
{json.dumps(intent_data, ensure_ascii=False)}

查询到的健康数据：
{json.dumps(health_data, ensure_ascii=False, default=str)}

请结合查询意图和实际健康数据回答用户问题。
如果数据为空，请明确说明没有查询到相关记录，不要编造任何统计结果。
""",
            ),
        ]

        response = await self.model.ainvoke(messages)

        content = response.content

        if isinstance(content, str):
            return content

        if isinstance(content, list):
            parts = []

            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict) and item.get("text"):
                    parts.append(item["text"])

            return "\n".join(parts)

        return str(content)
