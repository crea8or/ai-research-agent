from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "AI Research Agent API"
    description: str = "An AI research agent that can perform various tasks."
    app_version: str = "0.1.0"
    environment: str = "development"

    database_url: str

    frontend_url: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env", 
        extra="ignore"
    )

@lru_cache()
def get_settings() -> Settings:
    return Settings()