
from langgraph.graph import END, START, StateGraph

from app.agent.health_llm import HealthAgentLLM
from app.agent.health_nodes import HealthAgentNodes
from app.agent.health_state import HealthAgentState
from app.services.health_service import HealthService


def build_health_graph(
    health_service: HealthService,
    llm: HealthAgentLLM,
):
    """构建个人健康数据分析 Agent 工作流。"""

    nodes = HealthAgentNodes(
        health_service=health_service,
        llm=llm,
    )

    builder = StateGraph(HealthAgentState)

    # 注册节点。
    builder.add_node("analyze", nodes.analyze)
    builder.add_node("fetch", nodes.fetch)
    builder.add_node("answer", nodes.answer)

    # 起点进入意图识别节点。
    builder.add_edge(START, "analyze")

    def after_analyze(state: HealthAgentState) -> str:
        """判断意图识别是否成功。"""

        if state.get("status") == "analyzed":
            return "fetch"

        return "end"

    def after_fetch(state: HealthAgentState) -> str:
        """判断健康数据查询是否成功。"""

        if state.get("status") == "fetched":
            return "answer"

        return "end"

    # 意图识别完成后，根据状态决定是否查询数据。
    builder.add_conditional_edges(
        "analyze",
        after_analyze,
        {
            "fetch": "fetch",
            "end": END,
        },
    )

    # 数据查询完成后，根据状态决定是否生成回答。
    builder.add_conditional_edges(
        "fetch",
        after_fetch,
        {
            "answer": "answer",
            "end": END,
        },
    )

    # 回答生成后结束工作流。
    builder.add_edge("answer", END)

    return builder.compile()
