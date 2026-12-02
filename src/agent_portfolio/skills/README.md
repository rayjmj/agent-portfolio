# Skills · Function Calling 工具

这个目录是**运行时能力层**：每个技能都是一个 LangChain `@tool`，
通过 function calling（tool calling）交给大模型自主决定是否调用，
由 `ToolNode` 在本地执行，结果再回灌给模型继续推理。

> 和 `.github/skills/` 的区别：
> `.github/skills/` 是给 IDE 里的 AI 编程助手用的「开发技能」，不被应用加载；
> 这里的技能会真实执行代码、读写业务数据，属于线上行为的一部分。

## 目录内容

| 文件 | 内容 |
|---|---|
| `__init__.py` | 技能注册表：`LOCAL_SKILLS`（本地）+ `aget_skills()`（本地 + MCP 合并） |
| `knowledge_base.py` | `search_knowledge_base`：向量库检索（RAG） |
| `calculator.py` | `calculator`：表达式计算（演示用途，生产需换 AST 白名单） |

MCP 工具不写在这里：它们由仓库根目录 `.mcp.json` 描述，运行时经
`agent_portfolio.mcp.load_mcp_tools()` 发现，再由 `aget_skills()` 合并进来。

## 调用链路

```
用户输入 → agent 节点（model.bind_tools(tools)）
        → 模型返回 tool_calls → tools 节点（ToolNode(tools)）执行
        → ToolMessage 回灌 → agent 节点继续推理 → 最终回答
```

要点：

1. **模型只产出调用意图与参数**，真正执行在进程内，模型无法绕过代码逻辑。
2. 传给模型的 JSON Schema 由函数签名 + 类型注解 + docstring + pydantic `Field` 自动生成，
   所以 `description` 写得准不准，直接决定调用准确率。
3. 工具集合必须单一来源：`bind_tools` 与 `ToolNode` 都使用同一个 `tools` 列表
   （由 `aget_skills()` 产出），否则会出现「模型以为有某个工具」或「执行节点不认识该工具」的错误。

## 编写规范

**命名与描述**

- 函数名用 `动词_名词` 的 snake_case：`search_products`、`get_orders`、`create_after_sale_ticket`。
- docstring 面向模型，写清「什么时候该调用 / 什么时候不该调用 / 参数含义 / 返回什么」，
  不写实现细节。
- 参数用类型注解；可选参数给默认值；复杂参数用 `Annotated[..., Field(description=...)]`
  并在 pydantic 模型里校验范围（如 `top_k <= 10`）。

**安全边界**

- `user_id` / `session_id` 一律不放进参数：由 LangGraph 状态（或 `InjectedToolArg`）
  注入，并忽略模型传入的值。越权查询是本项目的一级红线。
- 不做 text2sql：订单、库存、金额走固定参数化查询，模型只负责选工具和填参数。
- 高风险写操作（建工单、退款）必须幂等：客户端或工具内部生成幂等键，
  并配合图里的 `interrupt_before` 走人工审批，审批通过前不落库。
- 工具内部捕获异常，返回结构化结果而不是抛栈：模型需要知道「失败原因」才能降级。

**返回约定**

- 失败时返回明确的错误码与提示，例如 `ORDER_NOT_FOUND`、`PERMISSION_DENIED`，
  不要返回空字符串让模型自行编造。
- 返回内容做裁剪：列表类只回 top-5 关键字段，避免完整 JSON 撑爆上下文。
- 不返回内部实现信息（SQL、堆栈、路径、密钥）。

## 新增技能

1. 在本目录新建模块，用 `@tool` 装饰一个纯函数。
2. 在 `__init__.py` 里导入并加入 `LOCAL_SKILLS`（`ALL_SKILLS` 是它的别名）。
3. 在 `tests/` 补单测，至少覆盖：正常调用、越权/非法参数、失败返回。
4. `src/agent_portfolio/prompts/system.md` 的「可用工具」由代码自动注入，
   无需手写；但如涉及新业务规则，应同步更新提示词里的硬性规则。
5. 技能数量变多后按业务域拆模块（`catalog.py` / `orders.py` / `policy.py` / `service.py`），
   注册表仍然只暴露一份列表；子图可通过子集绑定实现最小权限。
6. 如果这个能力其实由别的进程/团队提供，优先写进 `.mcp.json` 而不是这里，
   见 `src/agent_portfolio/mcp/README.md`。
