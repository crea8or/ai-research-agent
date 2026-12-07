from sqlmodel import Session, select

from app.models.user import User
from app.repositories import user_repository
from app.schemas.auth import UserRegister
from app.security.auth import (
    create_access_token,
    hash_password,
    verify_password,
)


def register_user(
    session: Session,
    data: UserRegister,
) -> User:
    existing_user = user_repository.get_by_email(session, str(data.email))

    if existing_user:
        raise ValueError("Email already registered")

    user = User(
        email=str(data.email),
        hashed_password=hash_password(data.password),
    )

    try:
        user_repository.create(session, user)
        session.commit()
        session.refresh(user)
        return user
    except Exception:
        session.rollback()
        raise


def authenticate_user(
    session: Session,
    email: str,
    password: str,
) -> str | None:
    user = user_repository.get_by_email(session, email)

    if not user or not user.is_active:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    return create_access_token(str(user.id))
