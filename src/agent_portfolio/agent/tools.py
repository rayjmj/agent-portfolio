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

@tool
def calculator(expression: str) -> str:
    """当你需要进行数学计算（比如算比例、加减乘除）时，使用这个工具。只接受数学表达式，如 '400 / 1000'。"""
    try:
        # 注意：真实项目千万别直接用 eval，这里仅作简单演示
        result = eval(expression, {"__builtins__": None}, {})
        return str(result)
    except Exception as e:
        return f"计算错误：{e}"
