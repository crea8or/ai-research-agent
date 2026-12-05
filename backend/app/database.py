import os

from sqlmodel import SQLModel, create_engine, Session

from app.config import get_settings

settings = get_settings()


DATABASE_URL = settings.database_url

engine  = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

def get_session():
    with Session(engine) as session:
        yield session
