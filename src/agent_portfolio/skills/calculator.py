"""金额计算技能。"""

from langchain_core.tools import tool


@tool
def calculator(expression: str) -> str:
    """当你需要进行数学计算（比如算比例、加减乘除）时，使用这个工具。只接受数学表达式，如 '400 / 1000'。"""
    try:
        # 注意：真实项目千万别直接用 eval，这里仅作简单演示
        result = eval(expression, {"__builtins__": None}, {})
        return str(result)
    except Exception as exc:
        return f"计算错误：{exc}"

