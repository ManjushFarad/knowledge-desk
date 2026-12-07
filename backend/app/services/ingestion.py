import hashlib
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import Document
from app.services.chunking import split_into_chunks
from app.services.embeddings import embeddings
from app.services.parsers import extract_text
from app.services.vector_store import add_chunks, existing_chunk_indexes

settings = get_settings()


async def ingest_file(session: AsyncSession, workspace_id: UUID, filename: str, content: bytes, collection: str | None = None) -> Document:
    digest = hashlib.sha256(content).hexdigest()
    existing = await session.scalar(select(Document).where(Document.workspace_id == workspace_id, Document.file_hash == digest))
    if existing:
        if existing.status == "completed":
            return existing
        document = existing
    else:
        folder = (Path(settings.UPLOAD_DIR).resolve() / str(workspace_id)).resolve()
        folder.mkdir(parents=True, exist_ok=True)
        safe_name = Path(filename).name
        file_path = folder / f"{digest}_{safe_name}"
        file_path.write_bytes(content)
        document = Document(
            filename=safe_name,
            file_hash=digest,
            file_path=str(file_path),
            file_type=Path(safe_name).suffix.lower().lstrip("."),
            file_size=len(content),
            collection_name=collection or settings.QDRANT_COLLECTION,
            workspace_id=workspace_id,
            status="processing",
            stage="extracting",
        )
        session.add(document)
        await session.flush()

    try:
        document.status = "processing"
        document.stage = "extracting"
        await session.commit()
        text, _page_count = extract_text(document.filename, content)
        chunks = split_into_chunks(text, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        if not chunks:
            raise ValueError("No readable text was found in this file")

        existing = await existing_chunk_indexes(workspace_id, document.collection_name, str(document.id), chunks)
        missing_indexes = [index for index in range(len(chunks)) if index not in existing]
        document.chunk_count = len(chunks)
        document.stage = "embedding"
        await session.commit()
        missing_chunks = [chunks[index] for index in missing_indexes]
        vectors = await embeddings.embed(missing_chunks, "RETRIEVAL_DOCUMENT")
        document.stage = "indexing"
        await session.commit()
        await add_chunks(workspace_id, document.collection_name, str(document.id), document.filename, missing_chunks, vectors, missing_indexes)
        document.chunk_count = len(chunks)
        document.status = "completed"
        document.stage = "complete"
        document.error_message = None
        await session.commit()
        await session.refresh(document)
        return document
    except Exception as error:
        document.status = "failed"
        document.stage = "failed"
        document.error_message = str(error)[:2000]
        await session.commit()
        raise


async def get_document(session: AsyncSession, document_id: UUID) -> Document | None:
    return await session.get(Document, document_id)
