"""认证与授权：用户身份、角色与依赖注入。"""

from agent_portfolio.auth.deps import build_thread_id, current_user, require_role
from agent_portfolio.auth.models import Role, User

__all__ = ["Role", "User", "current_user", "require_role", "build_thread_id"]
