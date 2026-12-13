from sqlmodel import Session

from app.repositories import memory_repository

VALID_MEMORY_TYPES = {"preference", "fact", "project", "general"}


def save_memory(
    session: Session, user_id: int, content: str, memory_type: str = "general"
):
    if memory_type not in VALID_MEMORY_TYPES:
        raise ValueError("Invalid memory type")

    if not content.strip():
        raise ValueError("Memory cannot be empty")

    memory = memory_repository.create(
        session=session,
        user_id=user_id,
        content=content.strip(),
        memory_type=memory_type,
    )

    session.commit()
    session.refresh(memory)

    return memory


def get_memories(session: Session, user_id: int):
    return memory_repository.get_user_memories(
        session,
        user_id,
    )
