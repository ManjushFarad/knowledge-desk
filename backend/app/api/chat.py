import json
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessageChunk
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import Conversation, Message, Workspace, WorkspaceCollection
from app.db.session import get_session
from app.schemas.api import ChatRequest, ConversationCreate
from app.services.identity import get_workspace
from app.services.rag_graph import build_rag_graph, load_history

router = APIRouter(tags=["Chat"])


@router.get("/conversations")
async def list_conversations(
    workspace: Workspace = Depends(get_workspace), session: AsyncSession = Depends(get_session)
) -> list[dict]:
    items = (await session.scalars(select(Conversation).where(Conversation.workspace_id == workspace.id).order_by(Conversation.created_at.desc()))).all()
    return [{"id": str(item.id), "title": item.title, "collection_name": item.collection_name, "created_at": item.created_at} for item in items]


@router.post("/conversations", status_code=201)
async def create_conversation(
    payload: ConversationCreate,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> dict:
    item = Conversation(title=payload.title[:240], collection_name=payload.collection_name or get_settings().QDRANT_COLLECTION, workspace_id=workspace.id)
    collection = await session.scalar(select(WorkspaceCollection).where(
        WorkspaceCollection.workspace_id == workspace.id, WorkspaceCollection.name == item.collection_name
    ))
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found in this workspace")
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return {"id": str(item.id), "title": item.title, "collection_name": item.collection_name}


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(
    conversation_id: UUID,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    conversation = await session.scalar(select(Conversation).where(Conversation.id == conversation_id, Conversation.workspace_id == workspace.id))
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = (await session.scalars(select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id))).all()
    return [{"role": item.role, "content": item.content, "created_at": item.created_at} for item in messages]


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: UUID,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> None:
    conversation = await session.scalar(select(Conversation).where(Conversation.id == conversation_id, Conversation.workspace_id == workspace.id))
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await session.delete(conversation)
    await session.commit()


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    workspace: Workspace = Depends(get_workspace),
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    settings = get_settings()
    collection = payload.collection_name or settings.QDRANT_COLLECTION
    conversation = await session.scalar(select(Conversation).where(
        Conversation.id == payload.conversation_id, Conversation.workspace_id == workspace.id
    )) if payload.conversation_id else None
    if payload.conversation_id and not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conversation:
        collection = conversation.collection_name
    else:
        collection_record = await session.scalar(select(WorkspaceCollection).where(
            WorkspaceCollection.workspace_id == workspace.id, WorkspaceCollection.name == collection
        ))
        if collection_record is None:
            raise HTTPException(status_code=404, detail="Collection not found in this workspace")
        conversation = Conversation(title=payload.query[:80], collection_name=collection, workspace_id=workspace.id)
        session.add(conversation)
        await session.commit()
        await session.refresh(conversation)
    history = await load_history(conversation.id, workspace.id)
    graph = build_rag_graph()
    state = {
        "query": payload.query,
        "collection_name": collection,
        "workspace_id": str(workspace.id),
        "conversation_id": str(conversation.id),
        "history": history,
        "sources": [],
        "answer": "",
    }

    async def events() -> AsyncIterator[str]:
        def emit(value: dict) -> str:
            return f"data: {json.dumps(value, ensure_ascii=False)}\n\n"

        answer = ""
        final_answer = ""
        sent_sources = False
        try:
            yield emit({"type": "conversation", "conversation_id": str(conversation.id)})
            async for event in graph.astream_events(state, version="v2"):
                name = event.get("name")
                if event.get("event") == "on_chain_end" and name == "retrieve":
                    output = event.get("data", {}).get("output", {})
                    sources = output.get("sources", []) if isinstance(output, dict) else []
                    yield emit({"type": "sources", "sources": sources})
                    sent_sources = True
                elif event.get("event") == "on_chain_end":
                    output = event.get("data", {}).get("output", {})
                    if isinstance(output, dict) and isinstance(output.get("answer"), str):
                        final_answer = output["answer"]
                elif event.get("event") == "on_chat_model_stream":
                    content = event.get("data", {}).get("chunk")
                    if isinstance(content, AIMessageChunk):
                        piece = content.content
                    else:
                        piece = getattr(content, "content", "")
                    if isinstance(piece, list):
                        piece = "".join(str(part.get("text", "")) for part in piece if isinstance(part, dict))
                    if piece:
                        answer += str(piece)
                        yield emit({"type": "token", "content": str(piece)})
            if final_answer and final_answer != answer:
                if final_answer.startswith(answer):
                    remainder = final_answer[len(answer) :]
                    if remainder:
                        yield emit({"type": "token", "content": remainder})
                else:
                    yield emit({"type": "replace", "content": final_answer})
            if not sent_sources:
                yield emit({"type": "sources", "sources": []})
            yield emit({"type": "done", "conversation_id": str(conversation.id)})
            yield "data: [DONE]\n\n"
        except Exception as error:
            yield emit({"type": "error", "message": str(error)})
            yield "data: [DONE]\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
