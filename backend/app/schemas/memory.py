from datetime import datetime

from pydantic import BaseModel, Field


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    memory_type: str = "general"


class MemoryResponse(BaseModel):
    id: int
    content: str
    memory_type: str
    created_at: datetime
