import hashlib
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import Document, Workspace, WorkspaceCollection
from app.db.session import get_session
from app.schemas.api import DocumentResponse
from app.services.ingestion import ingest_file
from app.services.identity import get_workspace
from app.services.vector_store import delete_document

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("")
async def list_documents(
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> dict:
    documents = (await session.scalars(select(Document).where(Document.workspace_id == workspace.id).order_by(Document.created_at.desc()))).all()
    return {"total": len(documents), "documents": [DocumentResponse.model_validate(item) for item in documents]}


@router.post("/upload", response_model=list[DocumentResponse])
async def upload_documents(
    files: list[UploadFile] = File(...),
    collection_name: str | None = None,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> list[DocumentResponse]:
    settings = get_settings()
    if not files:
        raise HTTPException(status_code=400, detail="Choose at least one file")
    collection_name = collection_name or settings.QDRANT_COLLECTION
    collection = await session.scalar(select(WorkspaceCollection).where(
        WorkspaceCollection.workspace_id == workspace.id, WorkspaceCollection.name == collection_name
    ))
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found in this workspace")
    saved = []
    for upload in files:
        filename = Path(upload.filename or "unknown").name
        content = await upload.read()
        if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(status_code=413, detail=f"{filename} exceeds the upload size limit")
        try:
            document = await ingest_file(session, workspace.id, filename, content, collection_name)
        except Exception:
            await session.rollback()
            digest = hashlib.sha256(content).hexdigest()
            document = await session.scalar(select(Document).where(Document.workspace_id == workspace.id, Document.file_hash == digest))
            if document is None:
                raise HTTPException(status_code=422, detail=f"Could not index {filename}")
        saved.append(DocumentResponse.model_validate(document))
    return saved


@router.delete("/{document_id}", status_code=204)
async def remove_document(
    document_id: UUID,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> None:
    document = await session.scalar(select(Document).where(Document.id == document_id, Document.workspace_id == workspace.id))
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        await delete_document(workspace.id, document.collection_name, str(document.id))
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Could not remove indexed chunks: {error}") from error
    Path(document.file_path).unlink(missing_ok=True)
    await session.delete(document)
    await session.commit()


@router.post("/{document_id}/retry", response_model=DocumentResponse)
async def retry_document(
    document_id: UUID,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> DocumentResponse:
    document = await session.scalar(select(Document).where(Document.id == document_id, Document.workspace_id == workspace.id))
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.status == "completed":
        raise HTTPException(status_code=409, detail="This document is already indexed")
    try:
        content = Path(document.file_path).read_bytes()
        updated = await ingest_file(session, workspace.id, document.filename, content, document.collection_name)
    except Exception as error:
        await session.rollback()
        updated = await session.scalar(select(Document).where(Document.id == document_id, Document.workspace_id == workspace.id))
        if updated is None:
            raise HTTPException(status_code=422, detail="The document could not be retried") from error
    if updated.status != "completed":
        raise HTTPException(status_code=422, detail=updated.error_message or "Indexing did not complete")
    return DocumentResponse.model_validate(updated)
