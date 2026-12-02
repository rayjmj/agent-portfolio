"""鉴权与会话命名空间的回归测试（不调用真实模型）。"""

import pytest
from fastapi.testclient import TestClient

from agent_portfolio.api import main as api
from agent_portfolio.auth.deps import build_thread_id
from agent_portfolio.auth.models import User
from agent_portfolio.auth.users import get_user
from agent_portfolio.config import settings


class FakeGraph:
    """替身：只记录调用参数，不做真实推理。"""

    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def astream(self, inputs, config=None):
        self.calls.append({"inputs": inputs, "config": config})
        yield {"agent": {"messages": [_FakeMessage("好")]}}


class _FakeMessage:
    def __init__(self, content: str) -> None:
        self.content = content


@pytest.fixture
def client(monkeypatch):
    fake = FakeGraph()

    async def fake_get_graph():
        return fake

    # /run 现在通过 get_graph() 按需编译图（含 MCP 发现），测试里整体替换
    monkeypatch.setattr(api, "get_graph", fake_get_graph)
    monkeypatch.setattr(settings, "auth_required", False)
    with TestClient(api.app) as c:
        c.fake_graph = fake
        yield c


def test_login_sets_session_and_me(client):
    resp = client.post("/auth/login", json={"user_id": "u001"})
    assert resp.status_code == 200
    assert resp.json()["role"] == "customer"

    me = client.get("/auth/me")
    assert me.json()["user_id"] == "u001"


def test_login_unknown_user(client):
    assert client.post("/auth/login", json={"user_id": "u999"}).status_code == 404


def test_analyst_cannot_use_customer_endpoint(client):
    client.post("/auth/login", json={"user_id": "a001"})
    resp = client.post("/run", json={"question": "我的订单到哪了"})
    assert resp.status_code == 403


def test_thread_id_is_namespaced_per_user_and_module(client):
    client.post("/auth/login", json={"user_id": "u001"})
    client.post("/run", json={"question": "我的订单到哪了", "session_id": "s1"})

    thread_id = client.fake_graph.calls[0]["config"]["configurable"]["thread_id"]
    assert thread_id == "u001:customer:s1"


def test_anonymous_falls_back_to_demo_user_in_dev(client):
    resp = client.post("/run", json={"question": "你好"})
    assert resp.status_code == 200
    thread_id = client.fake_graph.calls[0]["config"]["configurable"]["thread_id"]
    assert thread_id.startswith("u001:customer:")


def test_auth_required_blocks_anonymous(client, monkeypatch):
    monkeypatch.setattr(settings, "auth_required", True)
    assert client.post("/run", json={"question": "你好"}).status_code == 401
    assert client.get("/auth/me").status_code == 401


def test_build_thread_id_defaults_empty_session():
    user = get_user("u002")
    assert user is not None
    assert build_thread_id(user, "analyst", "") == "u002:analyst:default"