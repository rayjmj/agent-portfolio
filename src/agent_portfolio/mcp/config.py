"""读取并规范化 MCP 服务配置。

配置有两个来源，按下面的优先级取用（前者非空就不再读后者）：

1. `MCP_SERVERS` 环境变量：生产用。连接表由部署环境注入，与仓库文件无关；
2. `.mcp.json`：本地开发用，同时被 IDE（Claude Code / Cline / JetBrains）读取。

两者的区别是**服务形态**而非字段写法：本地用 stdio 拉子进程，部署连常驻的
http/sse 服务。同一份配置无法同时满足，所以按环境分开，而不是在一份文件里
用开关区分。

文件形态有三种历史写法，解析层只做「归一化」，输出统一的 `McpServerConfig`；
运行时用哪种传输由 `transport` 字段决定，配置形态不影响调用方。
"""

from __future__ import annotations

import json
import logging
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = REPO_ROOT / ".mcp.json"

logger = logging.getLogger(__name__)

Transport = Literal["stdio", "http", "sse"]

# 各家写法的别名统一收敛到三种传输
_TRANSPORT_ALIASES = {
    "stdio": "stdio",
    "http": "http",
    "streamable_http": "http",
    "streamable-http": "http",
    "streamablehttp": "http",
    "sse": "sse",
}

_ENV_REF = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?}")


class McpSettings(BaseSettings):
    """MCP 的运行时开关（环境变量前缀 MCP_），与全局 Settings 解耦以便单测。"""

    model_config = SettingsConfigDict(
        env_prefix="MCP_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 指定另一份配置文件（默认仓库根目录 .mcp.json）
    config_path: Path | None = None
    # 生产连接表：非空时取代 .mcp.json，含本次要连的服务
    servers: str = ""
    # 白名单：非空时只启用这里列出的服务
    enabled_servers: str = ""
    # 黑名单：总是禁用这里列出的服务
    disabled_servers: str = ""
    # 单个服务发现工具的超时（秒），超时即跳过，不阻塞整张图
    discovery_timeout: float = 15.0


@lru_cache(maxsize=1)
def get_mcp_settings() -> McpSettings:
    return McpSettings()


class McpServerConfig(BaseModel):
    """归一化后的单个 MCP 服务配置。"""

    model_config = ConfigDict(extra="ignore")

    name: str
    transport: Transport = "stdio"
    # stdio
    command: str | None = None
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    cwd: str | None = None
    # http / sse
    url: str | None = None
    headers: dict[str, str] = Field(default_factory=dict)
    # 开关与超时
    enabled: bool = True
    timeout: float | None = None

    @model_validator(mode="after")
    def _check_required_fields(self) -> "McpServerConfig":
        if self.transport == "stdio":
            if not self.command:
                raise ValueError(f"MCP 服务 {self.name!r} 缺少 command（stdio 必填）")
        elif not self.url:
            raise ValueError(f"MCP 服务 {self.name!r} 缺少 url（{self.transport} 必填）")
        return self

    def to_connection(self) -> dict[str, Any]:
        """转换成 langchain-mcp-adapters 的连接字典。"""
        if self.transport == "stdio":
            connection: dict[str, Any] = {
                "transport": "stdio",
                "command": self.command,
                "args": list(self.args),
            }
            if self.env:
                # 不传 env 时适配器会继承一部分父进程环境（PATH 等）
                connection["env"] = dict(self.env)
            if self.cwd:
                connection["cwd"] = self.cwd
            return connection

        connection = {
            "transport": "streamable_http" if self.transport == "http" else "sse",
            "url": self.url,
        }
        if self.headers:
            connection["headers"] = dict(self.headers)
        if self.timeout:
            connection["timeout"] = self.timeout
        return connection


def _split_names(value: str) -> set[str]:
    return {part.strip() for part in value.split(",") if part.strip()}


def _resolve_env(text: str, *, server: str) -> str:
    """展开 ${VAR} / ${VAR:-default}；未设置且无默认值时直接报错。"""

    def replace(match: re.Match[str]) -> str:
        var, default = match.group(1), match.group(2)
        if var in os.environ:
            return os.environ[var]
        if default is not None:
            return default
        raise ValueError(
            f"MCP 服务 {server!r} 引用了未设置的环境变量 {var}；"
            f"可写成 ${{{var}:-默认值}} 提供兜底"
        )

    return _ENV_REF.sub(replace, text)


def _resolve_list(values: Any, *, server: str) -> list[str]:
    if values is None:
        return []
    if isinstance(values, str):
        values = [values]
    return [_resolve_env(str(value), server=server) for value in values]


def _resolve_mapping(values: Any, *, server: str) -> dict[str, str]:
    if not isinstance(values, dict):
        return {}
    return {
        str(key): _resolve_env(str(value), server=server)
        for key, value in values.items()
    }


def detect_transport(raw: dict[str, Any]) -> str:
    """从原始配置推断归一化传输类型（stdio / http / sse）。

    兼容三种写法：`type`（Claude / JetBrains）、`transportType`（Cline）、
    以及省略时按 `url` / `command` 推断。
    """
    raw_transport = raw.get("type") or raw.get("transportType") or raw.get("transport")
    if raw_transport:
        key = str(raw_transport).strip().lower()
        transport = _TRANSPORT_ALIASES.get(key)
        if transport is None:
            raise ValueError(
                f"传输类型 {raw_transport!r} 不受支持；"
                f"可用：{', '.join(sorted(_TRANSPORT_ALIASES))}"
            )
        return transport
    if raw.get("url"):
        return "http"
    if raw.get("command"):
        return "stdio"
    raise ValueError("无法判断传输类型：缺少 url 或 command")


def _parse_server(name: str, raw: Any) -> McpServerConfig:
    if not isinstance(raw, dict):
        raise ValueError(f"MCP 服务 {name!r} 的配置必须是对象")

    try:
        transport = detect_transport(raw)
    except ValueError as exc:
        raise ValueError(f"MCP 服务 {name!r}：{exc}") from exc

    url = raw.get("url")
    command = raw.get("command")

    enabled = bool(raw.get("enabled", True)) and not bool(raw.get("disabled", False))
    timeout = raw.get("timeout")

    return McpServerConfig(
        name=name,
        transport=transport,  # type: ignore[arg-type]
        command=_resolve_env(str(command), server=name) if command else None,
        args=_resolve_list(raw.get("args"), server=name),
        env=_resolve_mapping(raw.get("env"), server=name),
        cwd=_resolve_env(str(raw["cwd"]), server=name) if raw.get("cwd") else None,
        url=_resolve_env(str(url), server=name) if url else None,
        headers=_resolve_mapping(raw.get("headers"), server=name),
        enabled=enabled,
        timeout=float(timeout) if timeout is not None else None,
    )


def resolve_config_path(path: Path | str | None = None) -> Path:
    if path is not None:
        return Path(path)
    configured = get_mcp_settings().config_path
    return Path(configured) if configured else DEFAULT_CONFIG_PATH


def _servers_from_env(raw: str) -> dict[str, Any]:
    """解析 `MCP_SERVERS`：JSON 对象，或 `name=url` 逗号分隔的简写。

    JSON 写法能用上全部字段（headers / timeout / sse / enabled）；
    简写只覆盖「http + 无特殊字段」这种最常见的情况。
    """
    text = raw.strip()
    if not text:
        return {}
    if text.startswith("{"):
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError(
                "MCP_SERVERS 的 JSON 必须是对象，形如 "
                '{"gateway": {"type": "http", "url": "http://mcp:9000/mcp"}}'
            )
        return data

    servers: dict[str, Any] = {}
    for item in text.split(","):
        part = item.strip()
        if not part:
            continue
        name, sep, url = part.partition("=")
        if not sep or not name.strip() or not url.strip():
            raise ValueError(
                f"MCP_SERVERS 无法解析 {part!r}；"
                "可写成 name=url，或用 JSON 对象写全字段"
            )
        servers[name.strip()] = {"type": "http", "url": url.strip()}
    return servers


def _servers_from_file(config_path: Path) -> dict[str, Any]:
    if not config_path.is_file():
        return {}

    data = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"MCP 配置文件 {config_path} 顶层必须是对象")

    # 兼容三种容器字段名
    servers = data.get("mcpServers") or data.get("servers") or {}
    if not isinstance(servers, dict):
        raise ValueError(f"MCP 配置文件 {config_path} 的 mcpServers 必须是对象")
    return servers


def config_source(path: Path | str | None = None) -> str:
    """本次实际生效的配置来源，供 CLI / 日志展示。"""
    if path is not None:
        return f"文件 {path}"
    if get_mcp_settings().servers.strip():
        return "环境变量 MCP_SERVERS"
    return f"文件 {resolve_config_path()}"


def load_mcp_config(path: Path | str | None = None) -> list[McpServerConfig]:
    """读取服务配置并返回全部服务（含被禁用的，方便 CLI 展示）。

    - 显式传入 `path` 时只读该文件（便于测试与临时验证）；
    - 否则 `MCP_SERVERS` 非空就用它，完全不读 `.mcp.json`；
    - 都没有时读默认配置文件，不存在则返回空列表：
      MCP 是可选能力，没有配置也应能正常启动。
    """
    settings = get_mcp_settings()
    if path is None and settings.servers.strip():
        servers = _servers_from_env(settings.servers)
        logger.info("MCP 配置来源：MCP_SERVERS 环境变量（%d 个服务）", len(servers))
        if settings.config_path:
            logger.warning("MCP_SERVERS 已设置，MCP_CONFIG_PATH 被忽略")
    else:
        config_path = resolve_config_path(path)
        servers = _servers_from_file(config_path)
        if not servers:
            logger.debug("MCP 配置文件 %s 不存在或为空，跳过 MCP", config_path)

    allow = _split_names(settings.enabled_servers)
    deny = _split_names(settings.disabled_servers)

    entries: list[McpServerConfig] = []
    for name, raw in servers.items():
        entry = _parse_server(name, raw)
        if allow and name not in allow:
            entry.enabled = False
        if name in deny:
            entry.enabled = False
        entries.append(entry)
    return entries


def enabled_servers(
    entries: list[McpServerConfig], names: list[str] | None = None
) -> list[McpServerConfig]:
    """过滤出本次实际要连接的服务：配置文件开关 + 调用方指定。"""
    wanted = set(names or [])
    return [
        entry
        for entry in entries
        if entry.enabled and (not wanted or entry.name in wanted)
    ]
