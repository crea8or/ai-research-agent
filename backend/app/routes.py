from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session

from app.database import engine

router = APIRouter()

@router.get("/")
def root():
    return {"message": "Welcome to the AI Research Agent API!"}

@router.get("/health")
def health_check():
    try:
        with Session(engine) as session:
            session.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": "connected"
            }
    except SQLAlchemyError as e:
        raise HTTPException(status_code=503, detail="Database unavailable") from e 
    