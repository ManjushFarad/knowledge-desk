from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from qdrant_client.http.exceptions import UnexpectedResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, Document, Workspace, WorkspaceCollection
from app.db.session import get_session
from app.schemas.api import CollectionCreate
from app.services.identity import get_workspace
from app.services.vector_store import collection_stats, create_named_collection, remove_collection

router = APIRouter(prefix="/collections", tags=["Collections"])


@router.get("")
async def get_collections(
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    names = (await session.scalars(
        select(WorkspaceCollection.name).where(WorkspaceCollection.workspace_id == workspace.id).order_by(WorkspaceCollection.name)
    )).all()
    return [await collection_stats(workspace.id, name) for name in names]


@router.post("", status_code=201)
async def add_collection(
    payload: CollectionCreate,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> dict:
    name = payload.name.strip().lower()
    exists = await session.scalar(select(WorkspaceCollection).where(
        WorkspaceCollection.workspace_id == workspace.id, WorkspaceCollection.name == name
    ))
    if exists:
        raise HTTPException(status_code=409, detail="That collection already exists")
    try:
        await create_named_collection(workspace.id, name)
        session.add(WorkspaceCollection(workspace_id=workspace.id, name=name))
        await session.commit()
    except Exception as error:
        await session.rollback()
        raise HTTPException(status_code=400, detail="Could not create collection") from error
    return await collection_stats(workspace.id, name)


@router.delete("/{name}", status_code=204)
async def delete_collection(
    name: str,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> None:
    collection = await session.scalar(select(WorkspaceCollection).where(
        WorkspaceCollection.workspace_id == workspace.id, WorkspaceCollection.name == name
    ))
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")
    try:
        await remove_collection(workspace.id, name)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except UnexpectedResponse as error:
        raise HTTPException(status_code=404, detail="Collection not found") from error
    documents = (await session.scalars(select(Document).where(
        Document.workspace_id == workspace.id, Document.collection_name == name
    ))).all()
    for document in documents:
        Path(document.file_path).unlink(missing_ok=True)
        await session.delete(document)
    conversations = (await session.scalars(select(Conversation).where(
        Conversation.workspace_id == workspace.id, Conversation.collection_name == name
    ))).all()
    for conversation in conversations:
        await session.delete(conversation)
    await session.delete(collection)
    await session.commit()
