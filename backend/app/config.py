from functools import lru_cache
from SQLAlchemy import create_engine

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Research Agent API"
    description: str = "An AI research agent that can perform various tasks."
    app_version: str = "0.1.0"
    environment: str = "development"

    database_url: str
    frontend_url: str = "http://localhost:5173"

    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
