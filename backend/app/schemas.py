from datetime import datetime
from uuid import UUID
from typing import Optional

from pydantic import BaseModel


# --- Meetings ---

class MeetingCreate(BaseModel):
    title: str
    transcript: str
    duration_minutes: Optional[int] = None
    participant_count: Optional[int] = None


class MeetingIngestResponse(BaseModel):
    meeting_id: UUID
    chunk_count: int
    action_item_count: int
    warning: Optional[str] = None


class MeetingListItem(BaseModel):
    id: UUID
    title: str
    uploaded_at: datetime
    action_item_count: int

    model_config = {"from_attributes": True}


class ChunkResponse(BaseModel):
    id: UUID
    chunk_index: int
    content: str
    start_char: int
    end_char: int

    model_config = {"from_attributes": True}


class ActionItemResponse(BaseModel):
    id: UUID
    meeting_id: UUID
    assignee: Optional[str] = None
    task: str
    deadline: Optional[str] = None
    priority: str
    status: str
    source_chunk_id: Optional[UUID] = None
    extracted_at: datetime

    model_config = {"from_attributes": True}


class MeetingDetail(BaseModel):
    id: UUID
    title: str
    raw_transcript: str
    uploaded_at: datetime
    duration_minutes: Optional[int] = None
    participant_count: Optional[int] = None
    chunks: list[ChunkResponse]
    action_items: list[ActionItemResponse]

    model_config = {"from_attributes": True}


# --- Search ---

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


class SearchResult(BaseModel):
    chunk_id: UUID
    meeting_id: UUID
    meeting_title: str
    content: str
    similarity: float

    model_config = {"from_attributes": True}


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]


# --- Action Items ---

class ActionItemUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
