from langchain_openai import ChatOpenAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agent_portfolio.agent.tools import calculator, search_knowledge_base
from agent_portfolio.config import settings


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


tools = [search_knowledge_base, calculator]
model = ChatOpenAI(
    model=settings.chat_model,
    api_key=settings.openai_api_key.get_secret_value(),
    base_url=settings.openai_base_url,
).bind_tools(tools)


def call_model(state: MessagesState):
    response = model.invoke(state["messages"])
    return {"messages": [response]}


builder = StateGraph(MessagesState)
builder.add_node("agent", call_model)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "agent")
# 如果模型决定调工具，就去 tools 节点；否则直接结束
builder.add_conditional_edges("agent", tools_condition)
# 工具执行完，把结果返回给 agent 继续思考
builder.add_edge("tools", "agent")

graph = builder.compile(checkpointer=_create_checkpointer())
