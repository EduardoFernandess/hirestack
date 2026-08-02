from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    secret_key: str = "dev-only-change-me-in-production-32chars"
    database_url: str = "postgresql+psycopg://hirestack:hirestack@127.0.0.1:5435/hirestack"
    redis_url: str = "redis://127.0.0.1:6382/0"
    celery_broker_url: str = "redis://127.0.0.1:6382/1"
    celery_result_backend: str = "redis://127.0.0.1:6382/2"
    storage_root: str = "media"
    oauth_google_client_id: str = "demo-google-client-id"
    llm_provider: str = "mock"
    access_token_minutes: int = 60

@lru_cache
def get_settings() -> Settings:
    return Settings()
