from sqlmodel import Session, select

from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.repositories import memory_repository
from app.services.llm_service import generate_response


# The model doesn't automatically remember previous requests.
# We retrieve previous messages from PostgreSQL and send them with each new request.
# For now, we send the entire conversation history.
# We will introduce context-window management and token limits later.
async def chat(
    session: Session,
    user: User,
    message: str,
    conversation_id: int | None,
) -> tuple[int, str]:

    if conversation_id is None:
        conversation = Conversation(
            user_id=user.id,
            title=message[:80],
        )
        session.add(conversation)
        session.commit()
        session.refresh(conversation)

    else:
        conversation = session.exec(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            )
        ).first()

        if conversation is None:
            raise ValueError("Conversation not found")

    previous_messages = session.exec(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at)
    ).all()

    history = [
        {"role": item.role, "content": item.content} for item in previous_messages
    ]

    history.append(
        {
            "role": "user",
            "content": message,
        }
    )

    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=message,
    )

    session.add(user_message)
    session.commit()

    memories = memory_repository.get_user_memories(
        session,
        user.id,
    )

    # For now, we use the 10 most recently saved memories. This is a simple baseline,
    # not semantic retrieval. Later, embeddings and vector search
    # will retrieve memories by relevance.
    memory_context = [memory.content for memory in memories[:10]]

    try:
        result = await generate_response(
            history=history,
            summary=conversation.summary,
            memories=memory_context,
        )
        response = result.content
        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=response,
        )

        session.add(assistant_message)
        session.commit()

        return conversation.id, response, result.usage

    except Exception:
        session.rollback()
        raise
