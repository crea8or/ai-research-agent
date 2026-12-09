from fastapi import APIRouter, Cookie, HTTPException, Response, status
from sqlmodel import select

from app.config import get_settings
from app.dependencies import CurrentUser, SessionDep
from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.auth import TokenResponse, UserLogin, UserRegister, UserResponse
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationResponse,
    MessageResponse,
)
from app.security.auth import create_access_token
from app.services.auth_service import authenticate_user, register_user
from app.services.chat_service import chat
from app.services.health_service import check_database_connection
from app.services.refresh_token_service import (
    InvalidRefreshTokenError,
    create_refresh_token,
    revoke_refresh_token,
    rotate_refresh_token,
)

router = APIRouter()
settings = get_settings()
REFRESH_COOKIE_NAME = "refresh_token"


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.refresh_cookie_secure
        or settings.environment.lower() == "production",
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path="/auth",
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        httponly=True,
        secure=settings.refresh_cookie_secure
        or settings.environment.lower() == "production",
        samesite="lax",
        path="/auth",
    )


@router.get("/")
def root():
    return {"message": "AI Research Agent API!", "status": "running"}


@router.get("/health")
def health():
    try:
        return {
            "status": "healthy",
        }
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Service unavailable") from exc


@router.get("/health/database")
def database_health(session: SessionDep):
    try:
        check_database_connection(session)

        return {"status": "healthy", "database": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


@router.post(
    "/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(data: UserRegister, session: SessionDep):
    try:
        return register_user(session, data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post("/auth/login", response_model=TokenResponse)
def login(data: UserLogin, response: Response, session: SessionDep):
    user = authenticate_user(
        session,
        str(data.email),
        data.password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.id is None:
        raise RuntimeError("Authenticated user has no database ID")

    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(session, user.id)
    try:
        session.commit()
    except Exception:
        session.rollback()
        raise

    set_refresh_cookie(response, refresh_token)

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh_access_token(
    response: Response,
    session: SessionDep,
    refresh_token: str | None = Cookie(default=None),
):
    if refresh_token is None:
        clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing refresh token",
        )

    try:
        user, rotated_token = rotate_refresh_token(session, refresh_token)
    except InvalidRefreshTokenError as exc:
        clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        ) from exc

    set_refresh_cookie(response, rotated_token)
    return {
        "access_token": create_access_token(str(user.id)),
        "token_type": "bearer",
    }


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    session: SessionDep,
    refresh_token: str | None = Cookie(default=None),
):
    if refresh_token is not None:
        revoke_refresh_token(session, refresh_token)

    clear_refresh_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/users/me", response_model=UserResponse)
def get_profile(user: CurrentUser):
    return user


@router.post("/ai/chat", response_model=ChatResponse)
async def chat_endpoint(
    data: ChatRequest,
    session: SessionDep,
    user: CurrentUser,
):
    try:
        conversation_id, response = await chat(
            session=session,
            user=user,
            message=data.message,
            conversation_id=data.conversation_id,
        )

        return ChatResponse(
            conversation_id=conversation_id,
            response=response,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="AI generation failed",
        ) from exc


# Security detail: Both below endpoints enforce conversation ownership.
# A user cannot retrieve another user's messages by guessing a conversation ID
@router.get(
    "/ai/conversations",
    response_model=list[ConversationResponse],
)
def list_conversations(
    session: SessionDep,
    user: CurrentUser,
):
    return session.exec(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.created_at.desc())
    ).all()


@router.get(
    "/ai/conversations/{conversation_id}/messages",
    response_model=list[MessageResponse],
)
def get_conversation_messages(
    conversation_id: int,
    session: SessionDep,
    user: CurrentUser,
):
    conversation = session.exec(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user.id,
        )
    ).first()

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return session.exec(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    ).all()
