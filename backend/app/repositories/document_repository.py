from sqlmodel import Session, select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk


def create_document(
    session: Session,
    document: Document,
) -> Document:

    session.add(document)
    session.flush()

    return document


def get_document(
    session: Session,
    document_id: str,
    user_id: int,
) -> Document | None:

    return session.exec(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == user_id,
        )
    ).first()


def list_documents(
    session: Session,
    user_id: int,
) -> list[Document]:

    return list(
        session.exec(
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
        ).all()
    )


def update_document_status(
    session: Session,
    document: Document,
    status: str,
    chunk_count: int = 0,
) -> None:

    document.status = status
    document.chunk_count = chunk_count

    session.add(document)


def delete_document(
    session: Session,
    document: Document,
) -> None:

    chunks = session.exec(
        select(DocumentChunk).where(DocumentChunk.document_id == document.id)
    ).all()

    for chunk in chunks:
        session.delete(chunk)

    session.delete(document)
