"""演示用用户表。

Phase 1 建好业务库后，应迁移到 Postgres 的 users 表（见 docs/roadmap.md）。
"""

from agent_portfolio.auth.models import User

DEMO_USERS: dict[str, User] = {
    "u001": User(id="u001", name="张三", role="customer"),
    "u002": User(id="u002", name="李四", role="customer"),
    "a001": User(id="a001", name="分析员小王", role="analyst"),
}


def get_user(user_id: str) -> User | None:
    return DEMO_USERS.get(user_id)
