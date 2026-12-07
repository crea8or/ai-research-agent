from sqlmodel import Session, select

from app.models.user import User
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
    existing_user = session.exec(
        select(User).where(User.email == data.email)
    ).first()

    if existing_user:
        raise ValueError("Email already registered")

    user = User(
        email=str(data.email),
        hashed_password=hash_password(data.password),
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return user


def authenticate_user(
    session: Session,
    email: str,
    password: str,
) -> str | None:
    user = session.exec(
        select(User).where(User.email == email)
    ).first()

    if not user or not verify_password(
        password,
        user.hashed_password,
    ):
        return None

    if not user.is_active:
        return None

    return create_access_token(str(user.id))