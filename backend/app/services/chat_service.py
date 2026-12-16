import logging
import time

from sqlmodel import Session, select

from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.repositories import memory_repository
from app.schemas.llm import LLMUsage
from app.services import metrics_service
from app.services.llm_service import generate_response
from app.services.summary_service import summarize_conversation

logger = logging.getLogger(__name__)

# The model doesn't automatically remember previous requests, so previous messages
# are loaded from PostgreSQL and sent with each new request. Once the unsummarized
# history grows past MAX_UNSUMMARIZED_MESSAGES, older messages are folded into a
# stored summary and only the newest messages are sent verbatim.
MAX_UNSUMMARIZED_MESSAGES = 10
RECENT_MESSAGES_KEPT = 4

# Only the most recent memories are used for now. Semantic retrieval comes later.
MEMORY_CONTEXT_LIMIT = 10


async def _summarize_older_messages(
    session: Session,
    conversation: Conversation,
    messages: list[Message],
) -> None:
    """Fold messages that no longer fit verbatim into the conversation summary."""
    summarized_count = conversation.summarized_message_count
    unsummarized_count = len(messages) - summarized_count

    if unsummarized_count <= MAX_UNSUMMARIZED_MESSAGES:
        return

    boundary = len(messages) - RECENT_MESSAGES_KEPT
    batch = messages[summarized_count:boundary]

    transcript = [{"role": item.role, "content": item.content} for item in batch]

    try:
        summary = await summarize_conversation(
            transcript,
            previous_summary=conversation.summary,
        )
    except Exception:
        # Answering the current question matters more than refreshing the summary.
        metrics_service.record_summarization_failure()
        logger.warning("Conversation summarization failed", exc_info=True)
        return

    conversation.summary = summary
    conversation.summarized_message_count = boundary
    session.add(conversation)
    session.commit()


async def chat(
    session: Session,
    user: User,
    message: str,
    conversation_id: int | None,
) -> tuple[int, str, LLMUsage]:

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

    await _summarize_older_messages(session, conversation, previous_messages)

    recent_messages = previous_messages[conversation.summarized_message_count :]

    history = [{"role": item.role, "content": item.content} for item in recent_messages]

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

    memory_context = [memory.content for memory in memories[:MEMORY_CONTEXT_LIMIT]]

    started_at = time.perf_counter()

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

        metrics_service.record_chat_success(
            latency_ms=(time.perf_counter() - started_at) * 1000,
            prompt_tokens=result.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens,
        )

        return conversation.id, response, result.usage

    except Exception:
        metrics_service.record_chat_error(
            latency_ms=(time.perf_counter() - started_at) * 1000,
        )
        session.rollback()
        raise
