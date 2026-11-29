"""命令行入口：启动 API 服务。"""

import uvicorn

from agent_portfolio.config import settings


def main() -> None:
    uvicorn.run(
        "agent_portfolio.api.main:app",
        host=settings.host,
        port=settings.port,
    )
