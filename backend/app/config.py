from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RecallOps"
    app_version: str = "0.1.0"

    # Groq LLM
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"

    # Hindsight Persistent Memory
    hindsight_base_url: str = "https://api.hindsight.ai"
    hindsight_api_key: str = ""
    hindsight_bank_id: str = "recallops-prod-incidents"

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "recallops"

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key.strip())

    @property
    def hindsight_configured(self) -> bool:
        # Local self-hosted servers may not require an API key, while Hindsight Cloud does.
        is_cloud = "api.hindsight.ai" in self.hindsight_base_url or "vectorize.io" in self.hindsight_base_url
        if is_cloud:
            return bool(self.hindsight_api_key.strip())
        return bool(self.hindsight_base_url.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
