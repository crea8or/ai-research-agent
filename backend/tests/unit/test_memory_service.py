import pytest

from app.services.memory_service import save_memory


@pytest.mark.unit
def test_save_memory(db_session, user):
    memory = save_memory(
        session=db_session,
        user_id=user.id,
        content="User prefers Python.",
        memory_type="preference",
    )

    assert memory.id is not None
    assert memory.user_id == user.id
    assert memory.content == "User prefers Python."


@pytest.mark.unit
def test_invalid_memory_type(db_session, user):
    with pytest.raises(ValueError):
        save_memory(
            session=db_session,
            user_id=user.id,
            content="Test memory",
            memory_type="invalid",
        )


@pytest.mark.unit
def test_empty_memory_rejected(db_session, user):
    with pytest.raises(ValueError):
        save_memory(
            session=db_session,
            user_id=user.id,
            content="   ",
        )
