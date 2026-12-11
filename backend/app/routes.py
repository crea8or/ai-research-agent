from fastapi import APIRouter, HTTPException, status
from sqlmodel import select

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
from app.services.auth_service import authenticate_user, register_user
from app.services.chat_service import chat
from app.services.health_service import check_database_connection

router = APIRouter()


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
def login(data: UserLogin, session: SessionDep):
    token = authenticate_user(
        session,
        str(data.email),
        data.password,
    )

    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "access_token": token,
        "token_type": "bearer",
    }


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
        conversation_id, response, usage = await chat(
            session=session,
            user=user,
            message=data.message,
            conversation_id=data.conversation_id,
        )

        return ChatResponse(
            conversation_id=conversation_id,
            response=response,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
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
