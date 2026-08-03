from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8", extra="ignore")

    anthropic_api_key: str = ""
    exchange_rate_api_key: str = ""

    rag_min_similarity: float = 0.55
    rag_top_k: int = 5

    cors_origins: str = "*"

    data_dir: str = "app/data"
    tariff_docs_dir: str = "app/data/tariff_docs"
    vectorstore_dir: str = "app/data/vectorstore"

    claude_model: str = "claude-sonnet-4-6"


settings = Settings()
