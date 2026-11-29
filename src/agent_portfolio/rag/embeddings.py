"""阿里云百炼（通义千问）Embedding 封装。

百炼同时提供 OpenAI 兼容接口，因此直接用 langchain_openai.OpenAIEmbeddings
即可，不需要额外安装 dashscope SDK。
"""

from functools import lru_cache

from langchain_openai import OpenAIEmbeddings

from agent_portfolio.config import settings

DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEFAULT_MODEL = "text-embedding-v4"
# text-embedding-v4 单次请求最多 10 条文本，超过会报 400
DEFAULT_BATCH_SIZE = 10


@lru_cache(maxsize=1)
def get_embeddings() -> OpenAIEmbeddings:
    """返回指向百炼的 Embeddings 实例，进程内复用同一个客户端。"""
    api_key = settings.dashscope_api_key
    if api_key is None:
        raise RuntimeError(
            "缺少 DASHSCOPE_API_KEY：请在 .env 中配置阿里云百炼的 API Key"
        )

    return OpenAIEmbeddings(
        model=settings.dashscope_embedding_model,
        api_key=api_key.get_secret_value(),
        base_url=settings.dashscope_base_url,
        dimensions=settings.dashscope_embedding_dimensions,
        chunk_size=settings.dashscope_embedding_batch_size,
        # 百炼只接受原始文本，不接受 OpenAI 的 token 数组
        check_embedding_ctx_length=False,
    )

