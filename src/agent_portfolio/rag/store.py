"""Qdrant 向量库封装：文档入库与相似度检索。"""

from functools import lru_cache

from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

from agent_portfolio.config import settings
from agent_portfolio.rag.embeddings import get_embeddings


def _url() -> str:
    return settings.qdrant_url


def collection_name() -> str:
    return settings.qdrant_collection


@lru_cache(maxsize=1)
def get_client() -> QdrantClient:
    # langchain-qdrant 目前把 qdrant-client 锁在 <1.16，而本地 server 是 1.20；
    # 版本检查只是警告，REST 接口兼容，这里直接跳过检查。
    return QdrantClient(url=_url(), check_compatibility=False)


def collection_exists() -> bool:
    return get_client().collection_exists(collection_name())


def get_vector_store() -> QdrantVectorStore:
    return QdrantVectorStore(
        client=get_client(),
        collection_name=collection_name(),
        embedding=get_embeddings(),
    )


def add_documents(documents: list[Document], *, recreate: bool = False) -> int:
    """把文档写入 Qdrant；recreate=True 时先清空同名 collection。"""
    QdrantVectorStore.from_documents(
        documents,
        embedding=get_embeddings(),
        url=_url(),
        collection_name=collection_name(),
        force_recreate=recreate,
        check_compatibility=False,
    )
    return len(documents)


def search(query: str, k: int = 4) -> list[Document]:
    """按语义检索最相关的 k 个文本块；collection 不存在时返回空列表。"""
    if not collection_exists():
        return []
    return get_vector_store().similarity_search(query, k=k)
