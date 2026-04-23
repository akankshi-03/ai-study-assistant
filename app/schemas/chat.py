from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.chat_message import ChatMessageRole


class ChatSessionCreateRequest(BaseModel):
    document_id: str
    title: str | None = None


class SourceChunkResponse(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    page_number: int | None
    chunk_index: int
    similarity_score: float
    content: str


class ChatSessionResponse(BaseModel):
    id: str
    document_id: str | None
    title: str | None
    created_at: datetime
    last_message_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ChatMessageCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=10000)


class ChatMessageResponse(BaseModel):
    id: str
    role: ChatMessageRole
    content: str
    created_at: datetime
    sources: list[SourceChunkResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ChatCompletionResponse(BaseModel):
    session: ChatSessionResponse
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse


class ChatMessageListResponse(BaseModel):
    session: ChatSessionResponse
    messages: list[ChatMessageResponse]
