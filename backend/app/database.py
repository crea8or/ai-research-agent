from sqlmodel import Session, create_engine

from app.config import get_settings

settings = get_settings()


DATABASE_URL = settings.database_url

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)


def get_session():
    with Session(engine) as session:
        yield session
