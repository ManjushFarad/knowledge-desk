from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class AccountCredentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=10, max_length=128)


class CollectionCreate(BaseModel):
    name: str = Field(min_length=2, max_length=128, pattern=r"^[a-zA-Z0-9_-]+$")


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=8000)
    collection_name: str | None = None
    conversation_id: UUID | None = None


class Source(BaseModel):
    document_id: str
    filename: str
    chunk_index: int
    text: str
    score: float


class DocumentResponse(BaseModel):
    id: UUID
    filename: str
    file_type: str
    file_size: int
    status: str
    stage: str
    chunk_count: int
    collection_name: str
    error_message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationCreate(BaseModel):
    title: str = "New conversation"
    collection_name: str | None = None


class MessageResponse(BaseModel):
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
