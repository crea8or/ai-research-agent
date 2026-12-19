import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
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
def pg_session():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not set")

    database_name = make_url(database_url).database or ""
    if not database_name.endswith("_test"):
        pytest.fail(
            "TEST_DATABASE_URL must point to a dedicated database ending in '_test'"
        )

    # Import the package so every model table is registered, including chunks.
    import app.models  # noqa: F401

    engine = create_engine(database_url)

    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

    # Start each test from a clean schema, but leave the final test's committed
    # rows in place so they can be inspected with SQL after the test run.
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)

    try:
        with Session(engine) as session:
            yield session
    finally:
        engine.dispose()


@pytest.fixture
def sample_pdf_bytes():
    from io import BytesIO

    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    font_ref = writer._add_object(font)
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref}),
        }
    )
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 72 720 Td (Python is a programming language.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)

    output = BytesIO()
    writer.write(output)
    return output.getvalue()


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
