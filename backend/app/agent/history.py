
from typing import Any, Iterable


# SQL Agent 历史上下文配置
HISTORY_MESSAGES = 6
HISTORY_TEXT_CHARS = 300
HISTORY_SQL_CHARS = 1200


def build_sql_history(
    messages: Iterable[Any],
) -> list[tuple[str, str]]:
    """
    构建 SQL Agent 的历史对话上下文。

    规则：
    1. 只保留 user 和 assistant 消息。
    2. 限制历史消息数量。
    3. 限制普通对话文本长度。
    4. 仅将成功执行的 assistant SQL 添加到历史上下文。
    5. 限制 SQL 长度，避免历史上下文过长。
    """
    history: list[tuple[str, str]] = []

    valid_messages = [
        message
        for message in messages
        if getattr(message, "role", None) in {"user", "assistant"}
    ]

    # 只保留最近的若干条消息
    for message in valid_messages[-HISTORY_MESSAGES:]:
        role = message.role

        content = str(getattr(message, "content", "") or "")
        content = content[:HISTORY_TEXT_CHARS]

        # 只有成功执行的 assistant 消息才附带 SQL
        query = getattr(message, "query", None)
        status = getattr(message, "status", "ok")

        if role == "assistant" and status == "ok" and query:
            query = str(query)[:HISTORY_SQL_CHARS]
            content += f"\n[query used: {query}]"

        history.append((role, content))

    return history
