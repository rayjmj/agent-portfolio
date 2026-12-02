from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from starlette.middleware.sessions import SessionMiddleware

from agent_portfolio.agent.graph import get_graph
from agent_portfolio.auth import User, build_thread_id, current_user, require_role
from agent_portfolio.auth.users import get_user
from agent_portfolio.config import settings

app = FastAPI(title="Agent Portfolio API")
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret.get_secret_value(),
    same_site="lax",
    https_only=settings.cookie_secure,
)


class LoginRequest(BaseModel):
    user_id: str


class RunRequest(BaseModel):
    question: str
    session_id: str = "default"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/login")
def login(req: LoginRequest, request: Request):
    user = get_user(req.user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    request.session["user_id"] = user.id
    return {"user_id": user.id, "name": user.name, "role": user.role}


@app.post("/auth/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


@app.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {"user_id": user.id, "name": user.name, "role": user.role}


@app.post("/run")
async def run_agent(req: RunRequest, user: User = Depends(require_role("customer"))):
    # 首次请求时按需编译：本地技能 + .mcp.json 里启用的 MCP 工具
    graph = await get_graph()

    # 初始状态
    inputs = {"messages": [HumanMessage(content=req.question)]}

    trace = []
    final_answer = ""

    # thread_id 带上用户与模块命名空间，避免跨用户/跨模块读到彼此历史
    config = {
        "configurable": {
            "thread_id": build_thread_id(user, "customer", req.session_id)
        }
    }
    async for event in graph.astream(inputs, config=config):
        for node_name, state in event.items():
            # 记录轨迹
            trace.append({"node": node_name, "status": "completed"})

            # 如果是 agent 节点，尝试提取最终回复
            if node_name == "agent":
                last_message = state["messages"][-1]
                if last_message.content:
                    final_answer = last_message.content

    return {"answer": final_answer or "（模型未返回文本答案）", "trace": trace}