"""命令行入口：启动服务或执行一次性任务。"""

import argparse
import asyncio

import uvicorn

from agent_portfolio.config import settings


def _describe_mcp(check: bool) -> None:
    """列出当前生效的 MCP 服务；--check 时实际探测连通性。"""
    from agent_portfolio.mcp import config_source, load_mcp_config, probe_servers

    source = config_source()
    entries = load_mcp_config()
    print(f"配置：{source}")
    if not entries:
        print("未找到任何 MCP 服务（文件不存在或为空）")
        return

    statuses = asyncio.run(probe_servers(config=entries)) if check else []
    by_name = {status.name: status for status in statuses}

    for entry in entries:
        state = "启用" if entry.enabled else "禁用"
        line = f"- {entry.name:<14} {entry.transport:<5} {state}"
        if entry.transport == "stdio":
            line += f"  {entry.command} {' '.join(entry.args)}".rstrip()
        else:
            line += f"  {entry.url}"
        status = by_name.get(entry.name)
        if status is not None and entry.enabled:
            if status.connected:
                tools = "、".join(status.tool_names) or "（空）"
                line += f"  ✅ {len(status.tool_names)} 个工具：{tools}"
            else:
                line += f"  ❌ {status.error}"
        print(line)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="agent-portfolio", description="电商智能客服 Agent"
    )
    subparsers = parser.add_subparsers(dest="command")

    serve = subparsers.add_parser("serve", help="启动 API 服务（默认行为）")
    serve.add_argument("--reload", action="store_true", help="开发模式热重载")

    subparsers.add_parser("seed", help="建表并写入演示数据（可重复执行）")

    mcp = subparsers.add_parser("mcp", help="查看当前生效的 MCP 服务")
    mcp.add_argument(
        "--check", action="store_true", help="实际连接并列出可用工具（可能较慢）"
    )

    args = parser.parse_args()

    if args.command == "seed":
        from agent_portfolio.db.seed import main as seed

        seed()
        return

    if args.command == "mcp":
        _describe_mcp(check=args.check)
        return

    uvicorn.run(
        "agent_portfolio.api.main:app",
        host=settings.host,
        port=settings.port,
        reload=getattr(args, "reload", False),
    )
