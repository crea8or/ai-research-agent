import pytest

from app.security.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.mark.unit
def test_password_hashing():
    password = "StrongPassword123!"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)


@pytest.mark.unit
def test_wrong_password_fails():
    hashed = hash_password("StrongPassword123!")

    assert not verify_password(
        "WrongPassword123!",
        hashed,
    )


@pytest.mark.unit
def test_jwt_creation_and_decoding():
    token = create_access_token("123")

    payload = decode_access_token(token)

    assert payload["sub"] == "123"
    assert "exp" in payload


@pytest.mark.unit
def test_invalid_jwt_fails():
    with pytest.raises(Exception):
        decode_access_token("invalid.token.value")
