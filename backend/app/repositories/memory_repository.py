from sqlmodel import Session, select

from app.models.memory import Memory


def create(
    session: Session, user_id: int, content: str, memory_type: str = "general"
) -> Memory:

    memory = Memory(user_id=user_id, content=content, memory_type=memory_type)

    session.add(memory)
    session.flush()

    return memory


def get_user_memories(session: Session, user_id: int) -> list[Memory]:

    return session.exec(
        select(Memory)
        .where(Memory.user_id == user_id)
        .order_by(Memory.created_at.desc())
    ).all()
