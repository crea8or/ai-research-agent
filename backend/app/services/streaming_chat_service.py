import time
from collections.abc import AsyncIterator

from sqlmodel import Session, select

from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.repositories import memory_repository
from app.services import metrics_service
from app.services.llm_service import stream_response


async def stream_chat(
    session: Session,
    user: User,
    message: str,
    conversation_id: int | None,
) -> AsyncIterator[dict]:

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
        .order_by(Message.created_at, Message.id)
    ).all()

    history = [
        {"role": item.role, "content": item.content} for item in previous_messages
    ]

    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=message,
    )

    session.add(user_message)
    session.commit()

    history.append(
        {
            "role": "user",
            "content": message,
        }
    )

    memories = memory_repository.get_user_memories(
        session,
        user.id,
    )

    memory_context = [item.content for item in memories[:10]]

    full_response = []
    usage = {}
    started_at = time.perf_counter()

    try:
        async for event in stream_response(
            history=history,
            summary=conversation.summary,
            memories=memory_context,
        ):
            if event["type"] == "token":
                full_response.append(event["content"])

            elif event["type"] == "usage":
                usage = event

            yield event

        if not usage:
            raise RuntimeError("LLM stream ended without completion")

        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content="".join(full_response),
        )

        session.add(assistant_message)
        session.commit()

        metrics_service.record_chat_success(
            latency_ms=(time.perf_counter() - started_at) * 1000,
            prompt_tokens=usage["prompt_tokens"],
            completion_tokens=usage["completion_tokens"],
        )

        yield {
            "type": "done",
            "conversation_id": conversation.id,
            "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage["completion_tokens"],
            "total_tokens": (usage["prompt_tokens"] + usage["completion_tokens"]),
        }

    except Exception:
        metrics_service.record_chat_error(
            latency_ms=(time.perf_counter() - started_at) * 1000,
        )
        session.rollback()
        raise
