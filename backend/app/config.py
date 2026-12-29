from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Research Agent API"
    description: str = "An AI research agent that can perform various tasks"
    app_version: str = "0.1.0"
    environment: str = "development"

    database_url: str
    frontend_url: str = "http://localhost:5173"

    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "llama3.2:1b"
    ollama_embedding_model: str = "nomic-embed-text"
    embedding_dimensions: int = 768

    chunk_size: int = 1000
    chunk_overlap: int = 200
    min_chunk_size: int = 100


@lru_cache
def get_settings() -> Settings:
    return Settings()
