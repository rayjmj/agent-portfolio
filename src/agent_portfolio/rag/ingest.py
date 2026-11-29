"""知识库入库：把示例文档切块后写入 Qdrant。

用法：uv run python -m agent_portfolio.rag.ingest
"""

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from agent_portfolio.rag.store import add_documents, collection_name

SAMPLE_DOCUMENTS = [
    Document(
        page_content=(
            "2023年第三季度经营数据：营业收入 1000 万元，营业成本 600 万元，"
            "毛利率 40%。相比去年同期营收 800 万元增长 25%，主要是华东区新客户放量。"
            "期间费用合计 200 万元，其中销售费用 120 万元、管理费用 80 万元。"
        ),
        metadata={"source": "2023年Q3财报.md", "year": 2023, "quarter": 3},
    ),
    Document(
        page_content=(
            "公司简介：我们是一家专注企业级 AI 应用的技术公司，主营业务包括"
            "智能客服、知识库问答系统和数据平台建设。团队规模 45 人，"
            "其中研发 30 人，总部位于杭州。"
        ),
        metadata={"source": "公司简介.md"},
    ),
    Document(
        page_content=(
            "产品线说明：目前有三条产品线。智能客服机器人（2022 年上线，"
            "已服务 60 家客户）、企业知识库助手（2023 年上线，主打文档检索增强）、"
            "数据洞察平台（内测中，预计 2024 年 Q1 发布）。"
        ),
        metadata={"source": "产品线说明.md"},
    ),
]


def split_documents(documents: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=40)
    return splitter.split_documents(documents)


def main() -> None:
    chunks = split_documents(SAMPLE_DOCUMENTS)
    count = add_documents(chunks, recreate=True)
    print(f"已写入 {count} 个文本块到 collection「{collection_name()}」")
    for chunk in chunks:
        print(f"  - {chunk.metadata['source']}: {chunk.page_content[:30]}...")


if __name__ == "__main__":
    main()
