"""模块说明：LangGraph 主图（agent ↔ tools 循环）。

- 提示词：从 agent_portfolio.prompts 渲染 SystemMessage
- 技能：本地 `@tool` + `.mcp.json` 里的 MCP 工具，经 `aget_skills()` 合并
- 编译时机：首次请求时按需编译（MCP 发现工具是异步的），结果进程内复用
"""

import asyncio
from collections.abc import Sequence
from datetime import date

from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agent_portfolio.config import settings
from agent_portfolio.prompts import render_system_message
from agent_portfolio.skills import aget_skills


def _create_checkpointer():
    """配置了 DATABASE_URL 时用 PostgreSQL 存会话记忆，否则保持无状态。"""
    if not settings.database_dsn:
        return None

    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg import Connection
    from psycopg.rows import dict_row

    conn = Connection.connect(
        settings.database_dsn,
        autocommit=True,
        prepare_threshold=0,
        row_factory=dict_row,
    )
    checkpointer = PostgresSaver(conn)
    checkpointer.setup()
    return checkpointer


def build_graph(
    tools: Sequence[BaseTool], *, checkpointer=None
) -> CompiledStateGraph:
    """用给定工具集编译图：工具决定 model 绑定的 schema，也决定 ToolNode 执行范围。"""
    tool_list = list(tools)
    model = ChatOpenAI(
        model=settings.chat_model,
        api_key=settings.openai_api_key.get_secret_value(),
        base_url=settings.openai_base_url,
    ).bind_tools(tool_list)
    tool_names = "、".join(tool.name for tool in tool_list)

    def system_message() -> SystemMessage:
        """每次请求重新渲染，保证日期等动态变量是最新的。"""
        return render_system_message(
            "system",
            company_name="本店",
            current_date=date.today().isoformat(),
            tool_names=tool_names,
        )

    def call_model(state: MessagesState):
        # System Message 放在最前面，历史消息与用户输入保持原样
        messages = [system_message(), *state["messages"]]
        return {"messages": [model.invoke(messages)]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", call_model)
    builder.add_node("tools", ToolNode(tool_list))

    builder.add_edge(START, "agent")
    # 如果模型决定调工具，就去 tools 节点；否则直接结束
    builder.add_conditional_edges("agent", tools_condition)
    # 工具执行完，把结果返回给 agent 继续思考
    builder.add_edge("tools", "agent")

    return builder.compile(checkpointer=checkpointer)


_compiled: CompiledStateGraph | None = None
_compile_lock = asyncio.Lock()


async def get_graph() -> CompiledStateGraph:
    """首次调用时发现技能（含 MCP）并编译图，之后复用同一实例。"""
    global _compiled
    if _compiled is not None:
        return _compiled
    async with _compile_lock:
        if _compiled is None:
            skills = await aget_skills()
            checkpointer = await asyncio.to_thread(_create_checkpointer)
            _compiled = build_graph(skills, checkpointer=checkpointer)
    return _compiled


def reset_graph() -> None:
    """改完 .mcp.json 或写测试时丢弃已编译图，下次请求重新发现工具。"""
    global _compiled
    _compiled = None
