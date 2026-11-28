from langchain_core.tools import tool

@tool
def search_knowledge_base(query: str) -> str:
    """当你需要查询公司内部文档或财报资料时，使用这个工具。"""
    # 这里先用假数据返回，后面你再接 ChromaDB
    return "2023年Q3的营收是 1000 万，成本是 600 万。"

@tool
def calculator(expression: str) -> str:
    """当你需要进行数学计算（比如算比例、加减乘除）时，使用这个工具。只接受数学表达式，如 '400 / 1000'。"""
    try:
        # 注意：真实项目千万别直接用 eval，这里仅作简单演示
        result = eval(expression, {"__builtins__": None}, {})
        return str(result)
    except Exception as e:
        return f"计算错误：{e}"