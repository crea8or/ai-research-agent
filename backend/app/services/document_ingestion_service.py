from uuid import uuid4

from sqlmodel import Session

from app.models.document import Document
from app.repositories import document_repository, vector_repository
from app.services.chunking_service import split_text
from app.services.document_extraction_service import extract_text
from app.services.embedding_service import generate_embeddings

MAX_FILE_SIZE = 10 * 1024 * 1024


async def ingest_document(
    session: Session,
    user_id: int,
    filename: str,
    content_type: str,
    file_content: bytes,
) -> Document:

    if not filename.lower().endswith((".pdf", ".txt")):
        raise ValueError("Only PDF and TXT files are supported")

    if not file_content:
        raise ValueError("File is empty")

    if len(file_content) > MAX_FILE_SIZE:
        raise ValueError("File exceeds 10 MB limit")

    document = Document(
        id=str(uuid4()),
        user_id=user_id,
        filename=filename,
        content_type=content_type,
        file_size=len(file_content),
        status="processing",
    )

    try:
        document_repository.create_document(
            session,
            document,
        )
        session.commit()

        pages = extract_text(filename, file_content)

        all_chunks = []
        all_metadata = []

        for page in pages:
            page_chunks = split_text(page["text"])

            for chunk in page_chunks:
                all_chunks.append(chunk)

                all_metadata.append(
                    {
                        "page": page["page"],
                        "chunk_index": len(all_chunks) - 1,
                        "filename": filename,
                    }
                )

        if not all_chunks:
            raise ValueError("No extractable text found in document")

        embeddings = await generate_embeddings(
            all_chunks,
            task="document",
        )

        vector_repository.create_chunks(
            session=session,
            user_id=user_id,
            document_id=document.id,
            chunks=all_chunks,
            embeddings=embeddings,
            metadata=all_metadata,
        )

        document_repository.update_document_status(
            session,
            document,
            status="completed",
            chunk_count=len(all_chunks),
        )

        session.commit()
        session.refresh(document)

        return document

    except Exception:
        session.rollback()

        document_repository.update_document_status(
            session,
            document,
            status="failed",
        )

        session.commit()

        raise
