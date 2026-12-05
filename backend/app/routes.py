from fastapi import APIRouter, HTTPException

from app.dependencies import SessionDep
from app.services.health_service import check_database_connection

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session

from app.database import engine

router = APIRouter()

@router.get("/")
def root():
    return {
        "message": "Welcome to the AI Research Agent API!",
        "status": "running"
    }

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

        return {
            "status": "healthy",
            "database": "connected"
            }
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    