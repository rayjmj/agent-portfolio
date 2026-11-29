"""FastAPI 依赖：从签名 Cookie 中解析当前用户，并按角色授权。

user_id 只来自服务端会话，绝不从请求体或查询参数读取。
"""

from fastapi import Depends, HTTPException, Request

from agent_portfolio.auth.models import Role, User
from agent_portfolio.auth.users import get_user
from agent_portfolio.config import settings

# AUTH_REQUIRED=false（本地开发）时，未登录请求会以此用户身份运行
DEFAULT_DEMO_USER_ID = "u001"


def current_user(request: Request) -> User:
    user_id = request.session.get("user_id")
    if user_id:
        user = get_user(user_id)
        if user is not None:
            return user

    if settings.auth_required:
        raise HTTPException(status_code=401, detail="未登录")

    demo_user = get_user(DEFAULT_DEMO_USER_ID)
    if demo_user is None:
        raise HTTPException(status_code=500, detail="演示用户缺失")
    return demo_user


def require_role(*allowed: Role):
    """依赖工厂：只允许指定角色访问该接口。"""

    def dependency(user: User = Depends(current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status_code=403, detail="无权访问该模块")
        return user

    return dependency


def build_thread_id(user: User, module: str, session_id: str | None) -> str:
    """会话 ID 加 user 前缀与模块命名空间，避免跨用户/跨模块读到彼此历史。"""
    return f"{user.id}:{module}:{session_id or 'default'}"
