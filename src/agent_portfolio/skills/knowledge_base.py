"""知识库检索技能。"""

from langchain_core.tools import tool


@tool
def search_knowledge_base(query: str) -> str:
    """当你需要查询公司内部文档或财报资料时，使用这个工具。"""
    from agent_portfolio.rag.store import search

    documents = search(query, k=4)
    if not documents:
        return "知识库中没有找到相关内容，请确认文档是否已入库。"
    return "\n\n".join(
        f"[{index}] {doc.page_content}" for index, doc in enumerate(documents, 1)
    )

