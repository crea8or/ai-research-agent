from dataclasses import asdict

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse, StreamingResponse
from sqlmodel import select

from app.dependencies import CurrentUser, SessionDep
from app.models.conversation import Conversation
from app.models.memory import Memory
from app.models.message import Message
from app.repositories import document_repository
from app.schemas.auth import TokenResponse, UserLogin, UserRegister, UserResponse
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationResponse,
    MessageResponse,
)
from app.schemas.document import DocumentResponse
from app.schemas.memory import MemoryCreate, MemoryResponse
from app.schemas.rag import RAGRequest, RAGResponse
from app.schemas.retrieval import (
    RetrievalRequest,
    RetrievalResponse,
)
from app.services.auth_service import authenticate_user, register_user
from app.services.chat_service import chat
from app.services.document_ingestion_service import (
    MAX_FILE_SIZE,
    ingest_document,
)
from app.services.health_service import (
    check_database_connection,
    check_llm_health,
    get_application_info,
    get_table_counts,
)
from app.services.memory_service import get_memories, save_memory
from app.services.metrics_service import get_metrics_snapshot
from app.services.rag_service import generate_rag_response
from app.services.retrieval_service import retrieve_context
from app.services.streaming_chat_service import stream_chat
from app.utils.sse import format_sse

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
    result = check_database_connection(session)

    return JSONResponse(
        status_code=200 if result.connected else 503,
        content={
            "status": "healthy" if result.connected else "unhealthy",
            "database": "connected" if result.connected else "disconnected",
            "latency_ms": result.latency_ms,
        },
    )


@router.get("/health/llm")
async def llm_health():
    result = await check_llm_health()
    healthy = result.reachable and result.model_available

    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "healthy" if healthy else "unhealthy",
            "ollama": "connected" if result.reachable else "unreachable",
            "model": result.model,
            "model_available": result.model_available,
            "latency_ms": result.latency_ms,
        },
    )


@router.get("/health/overview")
def system_overview(session: SessionDep):
    try:
        counts = get_table_counts(session)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from exc

    return {
        "application": asdict(get_application_info()),
        "counts": asdict(counts),
        "llm_metrics": asdict(get_metrics_snapshot()),
    }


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


@router.post("/ai/chat/stream")
async def stream_chat_endpoint(
    data: ChatRequest,
    session: SessionDep,
    user: CurrentUser,
):
    async def event_generator():
        try:
            async for event in stream_chat(
                session=session,
                user=user,
                message=data.message,
                conversation_id=data.conversation_id,
            ):
                event_type = event["type"]

                yield format_sse(event_type, event)

        except ValueError as exc:
            yield format_sse(
                "error",
                {"message": str(exc)},
            )

        except Exception:
            yield format_sse(
                "error",
                {"message": "AI generation failed"},
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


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


@router.post("/ai/memories", response_model=MemoryResponse, status_code=201)
def create_memory(
    data: MemoryCreate,
    session: SessionDep,
    user: CurrentUser,
):
    try:
        return save_memory(
            session,
            user.id,
            data.content,
            data.memory_type,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@router.get(
    "/ai/memories",
    response_model=list[MemoryResponse],
)
def list_memories(
    session: SessionDep,
    user: CurrentUser,
):
    return get_memories(session, user.id)


@router.delete("/ai/memories/{memory_id}", status_code=204)
def delete_memory(
    memory_id: int,
    session: SessionDep,
    user: CurrentUser,
):
    memory = session.get(Memory, memory_id)

    if memory is None or memory.user_id != user.id:
        raise HTTPException(status_code=404, detail="Memory not found")

    session.delete(memory)
    session.commit()


@router.post(
    "/documents/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    session: SessionDep,
    user: CurrentUser,
    file: UploadFile = File(...),
):
    try:
        filename = file.filename or ""

        if not filename.lower().endswith((".pdf", ".txt")):
            raise HTTPException(
                status_code=415,
                detail="Only PDF and TXT files are supported",
            )

        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File exceeds 10 MB limit",
            )

        return await ingest_document(
            session=session,
            user_id=user.id,
            filename=filename,
            content_type=file.content_type or "application/octet-stream",
            file_content=content,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    finally:
        await file.close()


@router.get(
    "/documents",
    response_model=list[DocumentResponse],
)
def get_documents(
    session: SessionDep,
    user: CurrentUser,
):
    return document_repository.list_documents(
        session,
        user.id,
    )


@router.post(
    "/documents/search",
    response_model=RetrievalResponse,
)
async def search_documents(
    data: RetrievalRequest,
    session: SessionDep,
    user: CurrentUser,
):
    try:
        results = await retrieve_context(
            session=session,
            user_id=user.id,
            query=data.query,
            top_k=data.top_k,
            document_id=data.document_id,
            min_similarity=data.min_similarity,
        )

        return RetrievalResponse(
            query=data.query,
            results=results,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@router.post(
    "/ai/rag",
    response_model=RAGResponse,
)
async def rag_chat(
    data: RAGRequest,
    session: SessionDep,
    user: CurrentUser,
):
    try:
        result = await generate_rag_response(
            session=session,
            user_id=user.id,
            question=data.question,
            top_k=data.top_k,
            document_id=data.document_id,
        )

        return RAGResponse(**result)

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc
