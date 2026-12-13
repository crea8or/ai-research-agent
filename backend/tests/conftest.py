import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine


def pytest_configure():
    os.environ["DATABASE_URL"] = "sqlite://"
    os.environ["JWT_SECRET_KEY"] = "pytest-only-secret-key-with-at-least-32-bytes"


@pytest.fixture
def test_engine():
    # Import the package so SQLModel registers every model table, including memories.
    import app.models  # noqa: F401

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # Note: Do not use SQLModel.metadata.create_all() in production.
    SQLModel.metadata.create_all(engine)

    yield engine

    SQLModel.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(test_engine):
    from app.database import get_session
    from app.main import app

    def override_get_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def db_session(test_engine):
    with Session(test_engine) as session:
        yield session


@pytest.fixture
def user(db_session):
    from app.models.user import User

    fixture_user = User(
        email="fixture-user@example.com",
        hashed_password="pytest-only-hashed-password",
    )
    db_session.add(fixture_user)
    db_session.commit()
    db_session.refresh(fixture_user)

    return fixture_user
