# Prompts · 运行时 System Message

这个目录里的文件**在应用运行时**被读取：每个 LangGraph 节点在调用大模型前，
把对应模板渲染成 `SystemMessage`，和用户输入、历史消息一起打包发给模型。

> 和 `.github/copilot-instructions.md` 的区别：
> 那份是写给 IDE 里的 AI 编程助手的（约束怎么改代码，不进运行时）；
> 这份是写给业务模型的（约束怎么回答用户，每个请求都会注入）。

## 目录内容

| 文件 | 用途 | 变量 |
|---|---|---|
| `system.md` | 客服 Agent 主 System Message，`agent/graph.py` 的 `call_model` 节点每次调用模型时注入 | `company_name`、`current_date`、`tool_names` |
| `router.md` | 意图路由节点：输出 `intent` + `confidence`，供主图条件边分流 | `question`、`history` |
| `__init__.py` | 模板加载与渲染（`load_system_template` / `load_chat_prompt` / `render_system_message`） | — |

模板是包数据，跟着 `agent_portfolio` 一起安装，不依赖仓库根目录。

## 编写规则

1. UTF-8 Markdown，纯正文，无 frontmatter。
2. 变量用单花括号 `{name}`；需要输出字面量花括号时写 `{{` / `}}`。
3. 提示词里不要出现密钥、内网地址、真实用户数据。
4. 变量必须由节点显式传入；缺失时直接抛 `KeyError`——宁可启动/调用即失败，
   也不要把 `{name}` 原样发给模型。
5. 一个节点一个模板，不要在一个模板里塞多个角色的职责；
   节点特有的输出格式（如路由的 `intent:` 行）写在模板末尾。

## 使用方式

```python
from agent_portfolio.prompts import load_chat_prompt, render_system_message

# 1) 只取 System Message（适合 router.md 这类自包含模板）
system_message = render_system_message(
    "system",
    company_name="本店",
    current_date="2026-12-02",
    tool_names="search_knowledge_base、calculator",
)

route = render_system_message(
    "router",
    question="订单 O1002 发货了吗",
    history="（无）",
)

# 2) 渲染成「System + Human」，用户输入作为 {input}
messages = load_chat_prompt("system").format_messages(
    company_name="本店",
    current_date="2026-12-02",
    tool_names="search_knowledge_base、calculator",
    input="订单 O1002 发货了吗",
)
```

## 新增模板

1. 在本目录新建 `<name>.md`，只写 System Message 正文。
2. 在上表登记用途与变量。
3. 节点里用 `render_system_message("<name>", **variables)`。
4. 补一条 `tests/test_prompts.py` 用例，确保变量都能渲染、无残留花括号。
5. 提示词改动按评测流程走（`docs/roadmap.md` Week 3），不要只看单条样例。

