import pytest

from app.schemas.auth import UserRegister
from app.services.auth_service import authenticate_user, register_user


@pytest.mark.unit
def test_register_user(db_session):
    data = UserRegister(
        email="test@example.com",
        password="StrongPassword123!",
    )

    user = register_user(db_session, data)

    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.hashed_password != data.password


@pytest.mark.unit
def test_duplicate_registration_fails(db_session):
    data = UserRegister(
        email="test@example.com",
        password="StrongPassword123!",
    )

    register_user(db_session, data)

    with pytest.raises(ValueError):
        register_user(db_session, data)


@pytest.mark.unit
def test_authenticate_user(db_session):
    data = UserRegister(
        email="test@example.com",
        password="StrongPassword123!",
    )

    register_user(db_session, data)

    token = authenticate_user(
        db_session,
        "test@example.com",
        "StrongPassword123!",
    )

    assert token is not None
