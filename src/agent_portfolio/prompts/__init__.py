"""运行时提示词包：节点在调用模型前渲染模板，渲染结果作为消息发给模型。

约定：
- 每个模板是一个 Markdown 文件，正文即 System Message，变量写 {variable}。
- 业务代码只引用模板名，不内联提示词；改文案不需要动 Python。
- 模板作为包数据随 wheel 一起分发，任意工作目录下都能解析到。
"""

from functools import lru_cache
from pathlib import Path
from typing import Any, cast

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate

PROMPTS_DIR = Path(__file__).parent


def _template_path(name: str) -> Path:
    path = PROMPTS_DIR / f"{name}.md"
    if not path.is_file():
        available = sorted(p.stem for p in PROMPTS_DIR.glob("*.md"))
        raise FileNotFoundError(
            f"提示词模板不存在：{path}；现有模板：{', '.join(available) or '（空）'}"
        )
    return path


@lru_cache(maxsize=None)
def load_system_template(name: str) -> SystemMessagePromptTemplate:
    """加载单个 System Message 模板（尚未填充变量）。"""
    return SystemMessagePromptTemplate.from_template(
        _template_path(name).read_text(encoding="utf-8")
    )


@lru_cache(maxsize=None)
def load_chat_prompt(name: str) -> ChatPromptTemplate:
    """加载「System Message + 用户输入」两段式模板，用户输入变量为 {input}。"""
    return ChatPromptTemplate.from_messages(
        [load_system_template(name), ("human", "{input}")]
    )


def render_system_message(name: str, **variables: Any) -> SystemMessage:
    """渲染成可直接发给模型的 SystemMessage；缺少变量会直接抛 KeyError。"""
    return cast(SystemMessage, load_system_template(name).format(**variables))

