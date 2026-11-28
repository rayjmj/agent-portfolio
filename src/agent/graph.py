from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_openai import ChatOpenAI
from src.agent.tools import search_knowledge_base, calculator
import os

# 初始化模型和工具
tools = [search_knowledge_base, calculator]
model = ChatOpenAI(model="deepseek-chat", api_key=os.getenv("OPENAI_API_KEY"), base_url=os.getenv("OPENAI_BASE_URL")).bind_tools(tools)

# 定义模型节点
def call_model(state: MessagesState):
    response = model.invoke(state["messages"])
    return {"messages": [response]}

# 构建图
builder = StateGraph(MessagesState)
builder.add_node("agent", call_model)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "agent")
# 如果模型决定调工具，就去 tools 节点；否则直接结束
builder.add_conditional_edges("agent", tools_condition)
# 工具执行完，把结果返回给 agent 继续思考
builder.add_edge("tools", "agent")

graph = builder.compile()