"""技能注册表：模型通过 function calling 可调用的全部工具。

本地技能是进程内 `@tool`；MCP 技能由 `.mcp.json` 描述、按需连接。
两者在 `aget_skills()` 里合并成一份工具列表，模型绑定与 ToolNode 都只认它，
避免「图里绑了 A、执行节点跑了 B」这类不一致。
"""

import logging

from langchain_core.tools import BaseTool

from agent_portfolio.mcp.client import load_mcp_tools, tool_source
from agent_portfolio.skills.calculator import calculator
from agent_portfolio.skills.knowledge_base import search_knowledge_base

logger = logging.getLogger(__name__)

# 进程内技能，无需外部进程即可用
LOCAL_SKILLS: list[BaseTool] = [search_knowledge_base, calculator]

# 向后兼容：不启用 MCP 时的技能集合
ALL_SKILLS: list[BaseTool] = LOCAL_SKILLS


def merge_skills(local: list[BaseTool], remote: list[BaseTool]) -> list[BaseTool]:
    """本地技能优先；同名远程工具加服务前缀，保证工具名全局唯一。"""
    merged = list(local)
    used = {tool.name for tool in merged}
    for tool in remote:
        if tool.name in used:
            server = tool_source(tool) or "mcp"
            renamed = f"{server}__{tool.name}"
            logger.warning(
                "MCP 工具 %s 与已有工具同名，已重命名为 %s", tool.name, renamed
            )
            tool.name = renamed
        used.add(tool.name)
        merged.append(tool)
    return merged


async def aget_skills(*, include_mcp: bool = True) -> list[BaseTool]:
    """运行时技能全集：本地技能 + 当前可用的 MCP 工具。

    MCP 不可用不会抛异常，只退化为本地技能，保证服务始终可启动。
    """
    if not include_mcp:
        return list(LOCAL_SKILLS)
    return merge_skills(LOCAL_SKILLS, await load_mcp_tools())


__all__ = [
    "ALL_SKILLS",
    "LOCAL_SKILLS",
    "aget_skills",
    "calculator",
    "merge_skills",
    "search_knowledge_base",
]
