from fastapi import FastAPI
from pydantic import BaseModel
from langchain_core.messages import HumanMessage

from agent_portfolio.agent.graph import graph

app = FastAPI(title="Agent Portfolio API")

class RunRequest(BaseModel):
    question: str
    session_id: str = "default"

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/run")
def run_agent(req: RunRequest):
    # 初始状态
    inputs = {"messages": [HumanMessage(content=req.question)]}

    trace = []
    final_answer = ""

    # 使用 stream 模式执行，这样能拿到每一步的节点名字
    config = {"configurable": {"thread_id": req.session_id}}
    for event in graph.stream(inputs, config=config):
        for node_name, state in event.items():
            # 记录轨迹
            trace.append({"node": node_name, "status": "completed"})

            # 如果是 agent 节点，尝试提取最终回复
            if node_name == "agent":
                last_message = state["messages"][-1]
                if last_message.content:
                    final_answer = last_message.content

    return {"answer": final_answer or "（模型未返回文本答案）", "trace": trace}
