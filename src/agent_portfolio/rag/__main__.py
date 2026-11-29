"""自检：真实调用一次百炼 Embedding，打印维度与相似度。

用法：uv run python -m agent_portfolio.rag
"""

from agent_portfolio.rag import get_embeddings

embeddings = get_embeddings()
texts = ["2023年Q3的营收是 1000 万", "公司第三季度的收入为一千万元"]
vectors = embeddings.embed_documents(texts)

print(f"模型: {embeddings.model}")
print(f"向量数量: {len(vectors)}，维度: {len(vectors[0])}")

dot = sum(a * b for a, b in zip(*vectors))
norm = [sum(x * x for x in v) ** 0.5 for v in vectors]
print(f"两句相似度: {dot / (norm[0] * norm[1]):.4f}")
