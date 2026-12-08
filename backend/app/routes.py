from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.dependencies import CurrentUser, SessionDep
from app.schemas.auth import TokenResponse, UserLogin, UserRegister, UserResponse
from app.services.auth_service import authenticate_user, register_user
from app.services.health_service import check_database_connection
from app.services.llm_service import generate_response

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


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    response: str


# NOTE: This is a basic generation endpoint. Conversation history, prompt
# templates, streaming, and context management will be added in subsequent
# iterations.
# TODO: Require CurrentUser here before exposing this endpoint outside local
# development.
@router.post("/ai/generate", response_model=ChatResponse)
async def generate(data: ChatRequest):
    try:
        result = await generate_response(data.prompt)
        return ChatResponse(response=result)
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail="AI model is currently unavailable"
        ) from exc
