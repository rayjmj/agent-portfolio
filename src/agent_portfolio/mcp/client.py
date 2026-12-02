"""把 MCP 服务动态转换成 LangChain 工具，供 function calling 使用。

设计要点：
1. **按需连接**：进程启动时只读配置，第一次真正需要工具时才拉起子进程 / 建连，
   没配置 MCP 的应用行为与之前完全一致。
2. **单服务隔离**：每个服务独立超时（`asyncio.wait_for`），一个服务卡住或崩溃
   只丢它自己的工具，不会让整张图不可用（对应 Cline 里的 -32001 超时）。
3. **来源可追溯**：工具 `metadata["mcp_server"]` 记录归属，便于命名去重与排查。
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from agent_portfolio.mcp.config import (
    McpServerConfig,
    enabled_servers,
    get_mcp_settings,
    load_mcp_config,
)

logger = logging.getLogger(__name__)


class McpServerStatus(BaseModel):
    """供 CLI 展示的探测结果。"""

    name: str
    transport: str
    enabled: bool
    connected: bool = False
    tool_names: list[str] = Field(default_factory=list)
    error: str | None = None


async def _discover(
    entry: McpServerConfig, timeout: float
) -> tuple[list[BaseTool], str | None]:
    """连接单个服务并取回工具；失败一律降级为 (空列表, 原因)。"""
    from langchain_mcp_adapters.client import MultiServerMCPClient

    client = MultiServerMCPClient({entry.name: entry.to_connection()})
    try:
        tools = await asyncio.wait_for(
            client.get_tools(server_name=entry.name), timeout=timeout
        )
    except TimeoutError:
        return [], f"发现工具超时（{timeout:g}s）"
    except Exception as exc:  # 连接失败、协议错误、子进程启动失败都走这里
        return [], f"{type(exc).__name__}: {exc}"

    for tool in tools:
        metadata = dict(tool.metadata or {})
        metadata["mcp_server"] = entry.name
        tool.metadata = metadata
    return list(tools), None


def tool_source(tool: BaseTool) -> str | None:
    """工具来自哪个 MCP 服务；本地技能返回 None。"""
    return (tool.metadata or {}).get("mcp_server")


async def load_mcp_tools(
    *,
    servers: Sequence[str] | None = None,
    config: list[McpServerConfig] | None = None,
    timeout: float | None = None,
) -> list[BaseTool]:
    """加载所有启用服务暴露的工具；不可用的服务会被跳过并记录日志。"""
    entries = config if config is not None else load_mcp_config()
    targets = enabled_servers(entries, list(servers) if servers else None)
    if not targets:
        return []

    default_timeout = timeout or get_mcp_settings().discovery_timeout
    outcomes = await asyncio.gather(
        *(
            _discover(entry, entry.timeout or default_timeout)
            for entry in targets
        )
    )

    tools: list[BaseTool] = []
    for entry, (found, error) in zip(targets, outcomes, strict=True):
        if error:
            logger.warning("MCP 服务 %s 不可用，已跳过：%s", entry.name, error)
            continue
        logger.info(
            "MCP 服务 %s（%s）提供 %d 个工具：%s",
            entry.name,
            entry.transport,
            len(found),
            "、".join(tool.name for tool in found) or "（空）",
        )
        tools.extend(found)
    return tools


async def probe_servers(
    *,
    config: list[McpServerConfig] | None = None,
    timeout: float | None = None,
) -> list[McpServerStatus]:
    """`agent-portfolio mcp --check` 用：逐个服务探测，不抛异常。"""
    entries = config if config is not None else load_mcp_config()
    default_timeout = timeout or get_mcp_settings().discovery_timeout

    statuses: list[McpServerStatus] = []
    for entry in entries:
        status = McpServerStatus(
            name=entry.name, transport=entry.transport, enabled=entry.enabled
        )
        if entry.enabled:
            found, error = await _discover(entry, entry.timeout or default_timeout)
            status.connected = error is None
            status.tool_names = [tool.name for tool in found]
            status.error = error
        statuses.append(status)
    return statuses

