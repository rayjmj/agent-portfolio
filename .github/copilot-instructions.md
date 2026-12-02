<!--
# 全局 System Prompt（GitHub Copilot 自动加载）

## 这个文件是什么
- 仓库级全局指令。GitHub Copilot Chat / Copilot Agent 在本仓库工作时会自动读取本文件，
  把正文当作「全局 System Prompt」注入上下文，不需要每次都手动 @ 它。
- 作用范围：只影响 IDE 里的 Copilot 辅助开发，**不会**影响运行时应用的行为。

## 当前状态
- 故意留空：正文暂不写任何规则，只用这段 HTML 注释说明用途，避免空文件让人误解。
- 想启用时，删除这段注释，直接写 Markdown 正文即可；注释内容不会进入 Copilot 上下文。

## 目录边界（重要）
`.github/` 只放**辅助开发**资产，运行时不加载：

| 路径 | 是什么 | 谁消费 |
|---|---|---|
| `.github/copilot-instructions.md` | 本文件，IDE 全局指令 | Copilot Chat / Agent |
| `.github/skills/` | 开发技能（如 `skill-creator`），按 `SKILL.md` 描述触发 | IDE 里的 AI 编程助手 |

应用运行时用到的资产全部在 Python 包内：

| 路径 | 是什么 | 谁消费 |
|---|---|---|
| `src/agent_portfolio/prompts/` | 节点调用模型前渲染的 System Message 模板（`{变量}` + LangChain 模板） | 业务模型 |
| `src/agent_portfolio/skills/` | `@tool` 函数，经 function calling 由模型选择、`ToolNode` 执行 | LangGraph 运行时 |
| `src/agent_portfolio/mcp/` | 读仓库根 `.mcp.json`，把 MCP 服务动态转成同一套工具 | LangGraph 运行时 |
| `.mcp.json` | MCP 服务清单（stdio / http 通用写法），IDE 与本项目共用 | 运行时 + IDE |

两者互不替代：`.github/` 约束「怎么改这个仓库的代码」，包内资产约束「应用怎么回答用户」。

## 建议填写的内容（写之前先想清楚，越具体越有效）
1. 项目概览：电商智能客服 Agent，FastAPI + LangGraph + DeepSeek + Qdrant + PostgreSQL。
2. 常用命令：`uv run agent-portfolio serve --reload`、`uv run agent-portfolio seed`、`uv run pytest`。
3. 编码约定：类型注解、pydantic 校验、`user_id` 只从会话注入、禁止 text2sql。
4. 边界与禁区：不提交 `.env`、不真实支付/物流、不新增未使用依赖、改动前先读 `docs/roadmap.md`。
5. 验证要求：改完跑 `pytest` 与 `get_errors`，新增行为补测试。

## 书写格式
- 纯 Markdown，无 frontmatter。
- 用短句和列表，避免大段散文；Copilot 对明确指令的遵循度更高。
- 本文件只写「长期稳定」的规则；一次性任务写进对话即可。
-->
