"""MCP 集成：配置加载 + 工具发现。

- `config.py`：读 `MCP_SERVERS`（部署）或 `.mcp.json`（本地 / IDE），
  兼容 Claude Code / Cline / JetBrains 三种写法
- `client.py`：把启用的服务转成 LangChain 工具（按需连接、单服务隔离超时）

仓库根的 `.mcp.json` 本身就是 VS Code Copilot、Claude Code 直接读的格式，
不需要额外导出；其它客户端自行导入即可。

包根只导出 CLI 需要的三个函数；工具发现相关的实现细节在 `client` 子模块里，
由 `agent_portfolio.skills` 直接引用。
"""

from agent_portfolio.mcp.client import probe_servers
from agent_portfolio.mcp.config import config_source, load_mcp_config

__all__ = [
    "config_source",
    "load_mcp_config",
    "probe_servers",
]
