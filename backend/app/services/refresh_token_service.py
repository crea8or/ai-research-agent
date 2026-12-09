import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import update
from sqlmodel import Session, select

from app.config import get_settings
from app.models.refresh_session import RefreshSession
from app.models.user import User

settings = get_settings()


class InvalidRefreshTokenError(Exception):
    pass


def create_refresh_token(session: Session, user_id: int) -> str:
    token = secrets.token_urlsafe(48)
    session.add(
        RefreshSession(
            user_id=user_id,
            token_hash=_hash_token(token),
            family_id=uuid4().hex,
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    return token


def rotate_refresh_token(
    session: Session,
    token: str,
) -> tuple[User, str]:
    token_hash = _hash_token(token)
    refresh_session = session.exec(
        select(RefreshSession)
        .where(RefreshSession.token_hash == token_hash)
        .with_for_update()
    ).first()

    if refresh_session is None:
        raise InvalidRefreshTokenError

    now = datetime.now(UTC)
    if refresh_session.revoked_at is not None:
        _revoke_family(session, refresh_session.family_id, now)
        session.commit()
        raise InvalidRefreshTokenError

    expires_at = refresh_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now:
        _revoke_family(session, refresh_session.family_id, now)
        session.commit()
        raise InvalidRefreshTokenError

    user = session.get(User, refresh_session.user_id)
    if user is None or not user.is_active:
        _revoke_family(session, refresh_session.family_id, now)
        session.commit()
        raise InvalidRefreshTokenError

    rotation = session.execute(
        update(RefreshSession)
        .where(
            RefreshSession.id == refresh_session.id,
            RefreshSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    if rotation.rowcount != 1:
        family_id = refresh_session.family_id
        session.rollback()
        _revoke_family(session, family_id, now)
        session.commit()
        raise InvalidRefreshTokenError

    replacement = secrets.token_urlsafe(48)
    session.add(
        RefreshSession(
            user_id=user.id,
            token_hash=_hash_token(replacement),
            family_id=refresh_session.family_id,
            expires_at=now + timedelta(days=settings.refresh_token_expire_days),
        )
    )

    try:
        session.commit()
    except Exception:
        session.rollback()
        raise

    return user, replacement


def revoke_refresh_token(session: Session, token: str) -> None:
    refresh_session = session.exec(
        select(RefreshSession).where(RefreshSession.token_hash == _hash_token(token))
    ).first()

    if refresh_session is None:
        return

    _revoke_family(session, refresh_session.family_id, datetime.now(UTC))
    session.commit()


def _hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def _revoke_family(
    session: Session,
    family_id: str,
    revoked_at: datetime,
) -> None:
    session.execute(
        update(RefreshSession)
        .where(
            RefreshSession.family_id == family_id,
            RefreshSession.revoked_at.is_(None),
        )
        .values(revoked_at=revoked_at)
    )
