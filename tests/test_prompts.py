"""提示词模板加载与渲染的回归测试。"""

from agent_portfolio.prompts import load_chat_prompt, render_system_message

SYSTEM_VARS = {
    "company_name": "本店",
    "current_date": "2026-12-02",
    "tool_names": "search_knowledge_base、calculator",
}


def test_system_prompt_renders_all_variables():
    message = render_system_message("system", **SYSTEM_VARS)

    assert message.type == "system"
    assert "本店" in message.content
    assert "2026-12-02" in message.content
    assert "search_knowledge_base" in message.content
    # 模板里不应残留未渲染的变量或未转义的花括号
    assert "{" not in message.content


def test_router_prompt_renders_question_and_history():
    message = render_system_message(
        "router",
        question="订单 O1002 发货了吗",
        history="用户：你好",
    )

    assert message.type == "system"
    assert "O1002" in message.content
    assert "用户：你好" in message.content
    assert "{" not in message.content


def test_chat_prompt_builds_system_and_human_messages():
    messages = load_chat_prompt("system").format_messages(
        **SYSTEM_VARS, input="订单 O1002 发货了吗"
    )

    assert [message.type for message in messages] == ["system", "human"]
    assert messages[-1].content == "订单 O1002 发货了吗"

