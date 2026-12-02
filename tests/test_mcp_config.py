"""MCP 配置解析：兼容 Claude Code / Cline / JetBrains 三种写法。"""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from agent_portfolio.mcp import config as mcp_config
from agent_portfolio.mcp.config import McpServerConfig, load_mcp_config

_ENV_KEYS = (
    "MCP_CONFIG_PATH",
    "MCP_SERVERS",
    "MCP_ENABLED_SERVERS",
    "MCP_DISABLED_SERVERS",
    "MCP_DISCOVERY_TIMEOUT",
)


@pytest.fixture(autouse=True)
def _clean_mcp_env(monkeypatch):
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    mcp_config.get_mcp_settings.cache_clear()
    yield
    mcp_config.get_mcp_settings.cache_clear()


def _write(tmp_path: Path, data: dict) -> Path:
    path = tmp_path / ".mcp.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_parses_claude_code_format_and_expands_env(tmp_path, monkeypatch):
    monkeypatch.setenv("MCP_FAKE_DIR", "/opt/fake")
    path = _write(
        tmp_path,
        {
            "mcpServers": {
                "demo": {
                    "type": "stdio",
                    "command": "uv",
                    "args": ["--directory", "${MCP_FAKE_DIR}", "run", "demo.py"],
                    "env": {"TOKEN": "${MCP_TOKEN:-fallback}"},
                }
            }
        },
    )

    (entry,) = load_mcp_config(path)

    assert entry.name == "demo"
    assert entry.transport == "stdio"
    assert entry.args == ["--directory", "/opt/fake", "run", "demo.py"]
    assert entry.env == {"TOKEN": "fallback"}
    assert entry.enabled is True


def test_parses_cline_format_with_disabled_flag(tmp_path):
    path = _write(
        tmp_path,
        {
            "mcpServers": {
                "fetch": {
                    "transportType": "stdio",
                    "command": "uvx",
                    "args": ["mcp-server-fetch"],
                    "timeout": 60,
                    "disabled": True,
                }
            }
        },
    )

    (entry,) = load_mcp_config(path)

    assert entry.transport == "stdio"
    assert entry.enabled is False
    assert entry.timeout == 60


def test_parses_remote_streamable_http(tmp_path, monkeypatch):
    monkeypatch.setenv("MCP_REMOTE_TOKEN", "secret-token")
    path = _write(
        tmp_path,
        {
            "mcpServers": {
                "remote": {
                    "type": "streamable-http",
                    "url": "https://example.com/mcp",
                    "headers": {"Authorization": "Bearer ${MCP_REMOTE_TOKEN}"},
                }
            }
        },
    )

    (entry,) = load_mcp_config(path)

    assert entry.transport == "http"
    assert entry.to_connection() == {
        "transport": "streamable_http",
        "url": "https://example.com/mcp",
        "headers": {"Authorization": "Bearer secret-token"},
    }


def test_parses_jetbrains_servers_key_and_infers_transport(tmp_path):
    path = _write(
        tmp_path,
        {"servers": {"sse-demo": {"url": "https://example.com/sse"}}},
    )

    (entry,) = load_mcp_config(path)

    assert entry.name == "sse-demo"
    assert entry.transport == "http"
    assert entry.command is None


def test_missing_env_var_without_default_fails_loudly(tmp_path):
    path = _write(
        tmp_path,
        {
            "mcpServers": {
                "demo": {"command": "uv", "args": ["run", "${NOT_SET_ANYWHERE}"]}
            }
        },
    )

    with pytest.raises(ValueError, match="NOT_SET_ANYWHERE"):
        load_mcp_config(path)


def test_stdio_without_command_is_rejected(tmp_path):
    path = _write(tmp_path, {"mcpServers": {"broken": {"type": "stdio"}}})

    with pytest.raises(ValidationError, match="command"):
        load_mcp_config(path)


def test_unsupported_transport_is_rejected(tmp_path):
    path = _write(
        tmp_path,
        {"mcpServers": {"ws": {"type": "websocket", "url": "ws://localhost:1"}}},
    )

    with pytest.raises(ValueError, match="websocket"):
        load_mcp_config(path)


def test_allow_and_deny_lists_toggle_servers(tmp_path, monkeypatch):
    path = _write(
        tmp_path,
        {
            "mcpServers": {
                "a": {"command": "echo"},
                "b": {"command": "echo"},
                "c": {"command": "echo"},
            }
        },
    )
    monkeypatch.setenv("MCP_ENABLED_SERVERS", "a,b")
    monkeypatch.setenv("MCP_DISABLED_SERVERS", "b")
    mcp_config.get_mcp_settings.cache_clear()

    states = {entry.name: entry.enabled for entry in load_mcp_config(path)}

    assert states == {"a": True, "b": False, "c": False}


def test_missing_config_file_returns_empty_list(tmp_path):
    assert load_mcp_config(tmp_path / "nope.json") == []


def test_env_servers_compact_form_replaces_file(tmp_path, monkeypatch):
    """MCP_SERVERS 非空时，仓库里的 stdio 配置完全不参与。"""
    path = _write(tmp_path, {"mcpServers": {"local": {"command": "echo"}}})
    monkeypatch.setenv("MCP_CONFIG_PATH", str(path))
    monkeypatch.setenv("MCP_SERVERS", "gateway=http://mcp-gateway:9000/mcp")
    mcp_config.get_mcp_settings.cache_clear()

    (entry,) = load_mcp_config()

    assert entry.name == "gateway"
    assert entry.to_connection() == {
        "transport": "streamable_http",
        "url": "http://mcp-gateway:9000/mcp",
    }


def test_env_servers_json_form_supports_headers_and_expansion(monkeypatch):
    monkeypatch.setenv("MCP_REMOTE_TOKEN", "secret-token")
    monkeypatch.setenv(
        "MCP_SERVERS",
        json.dumps(
            {
                "gateway": {
                    "type": "http",
                    "url": "https://mcp.example.com/mcp",
                    "headers": {"Authorization": "Bearer ${MCP_REMOTE_TOKEN}"},
                }
            }
        ),
    )
    mcp_config.get_mcp_settings.cache_clear()

    (entry,) = load_mcp_config()

    assert entry.headers == {"Authorization": "Bearer secret-token"}


def test_env_servers_invalid_entry_fails_loudly(monkeypatch):
    monkeypatch.setenv("MCP_SERVERS", "gateway")
    mcp_config.get_mcp_settings.cache_clear()

    with pytest.raises(ValueError, match="name=url"):
        load_mcp_config()


def test_explicit_path_wins_over_env_servers(tmp_path, monkeypatch):
    path = _write(tmp_path, {"mcpServers": {"local": {"command": "echo"}}})
    monkeypatch.setenv("MCP_SERVERS", "gateway=http://mcp-gateway:9000/mcp")
    mcp_config.get_mcp_settings.cache_clear()

    (entry,) = load_mcp_config(path)

    assert entry.name == "local"


def test_config_source_reports_where_servers_came_from(tmp_path, monkeypatch):
    path = _write(tmp_path, {"mcpServers": {"local": {"command": "echo"}}})
    monkeypatch.setenv("MCP_CONFIG_PATH", str(path))
    mcp_config.get_mcp_settings.cache_clear()
    assert mcp_config.config_source() == f"文件 {path}"

    monkeypatch.setenv("MCP_SERVERS", "local=echo")
    mcp_config.get_mcp_settings.cache_clear()
    assert mcp_config.config_source() == "环境变量 MCP_SERVERS"


def test_stdio_connection_shape_omits_empty_env():
    entry = McpServerConfig(name="x", transport="stdio", command="uvx", args=["pkg"])

    assert entry.to_connection() == {
        "transport": "stdio",
        "command": "uvx",
        "args": ["pkg"],
    }


def test_repository_config_is_valid():
    entries = load_mcp_config()

    assert entries, "仓库根目录应提供 .mcp.json"
    assert {entry.name for entry in entries} >= {"fetch"}

