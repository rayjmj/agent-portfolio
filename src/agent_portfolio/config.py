"""集中管理配置：从环境变量与 .env 读取，启动时校验。"""

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SESSION_SECRET = "dev-only-change-me"


class Settings(BaseSettings):
    """字段名自动映射到同名大写环境变量，例如 openai_api_key ← OPENAI_API_KEY。"""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 对话模型
    openai_api_key: SecretStr
    openai_base_url: str = "https://api.deepseek.com/v1"
    chat_model: str = "deepseek-chat"

    # Embedding（阿里云百炼）
    dashscope_api_key: SecretStr | None = None
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    dashscope_embedding_model: str = "text-embedding-v4"
    dashscope_embedding_dimensions: int | None = None
    dashscope_embedding_batch_size: int = 10

    # Qdrant 向量库
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "knowledge"

    # PostgreSQL 会话记忆（含密码，故用 SecretStr）
    database_url: SecretStr | None = None
    require_database: bool = False

    # 服务
    host: str = "127.0.0.1"
    port: int = 8000

    # 认证：本地开发默认不强制登录，生产置 AUTH_REQUIRED=true
    session_secret: SecretStr = SecretStr(DEV_SESSION_SECRET)
    cookie_secure: bool = False
    auth_required: bool = False

    @property
    def database_dsn(self) -> str | None:
        """供 psycopg 使用的连接串；未配置时返回 None。"""
        return self.database_url.get_secret_value() if self.database_url else None

    @model_validator(mode="after")
    def _check_required_in_production(self) -> "Settings":
        if self.require_database and not self.database_dsn:
            raise ValueError(
                "REQUIRE_DATABASE=true 但未配置 DATABASE_URL："
                "会话记忆会静默失效，请补齐配置"
            )
        if (
            self.auth_required
            and self.session_secret.get_secret_value() == DEV_SESSION_SECRET
        ):
            raise ValueError(
                "AUTH_REQUIRED=true 时必须配置 SESSION_SECRET，不能使用开发默认值"
            )
        return self


settings = Settings()
