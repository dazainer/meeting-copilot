import logging
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Meeting
from app.schemas import (
    MeetingCreate,
    MeetingIngestResponse,
    MeetingListItem,
    MeetingDetail,
)
from app.config import settings
from app.services.pipeline import ingest_meeting

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/meetings", tags=["meetings"])


@router.post("", response_model=MeetingIngestResponse)
def create_meeting(body: MeetingCreate, db: Session = Depends(get_db)):
    if not body.transcript or not body.transcript.strip():
        raise HTTPException(status_code=400, detail="Transcript cannot be empty")

    warning = None
    try:
        result = ingest_meeting(body.title, body.transcript, db)
    except httpx.ConnectError:
        logger.warning("Ollama is not reachable during ingestion")
        # This shouldn't normally propagate since extractor catches ConnectError,
        # but handle it defensively in case it comes from an unexpected call path.
        raise HTTPException(
            status_code=503,
            detail="Action item extraction unavailable — Ollama is not running",
        )

    # If extraction returned 0 items, check if Ollama is reachable to add a warning
    if result["action_item_count"] == 0:
        try:
            httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=3.0)
        except httpx.ConnectError:
            warning = "Action item extraction unavailable — Ollama is not running"

    return MeetingIngestResponse(
        meeting_id=result["meeting_id"],
        chunk_count=result["chunk_count"],
        action_item_count=result["action_item_count"],
        warning=warning,
    )


@router.get("", response_model=list[MeetingListItem])
def list_meetings(db: Session = Depends(get_db)):
    meetings = db.query(Meeting).order_by(Meeting.uploaded_at.desc()).all()
    return [
        MeetingListItem(
            id=m.id,
            title=m.title,
            uploaded_at=m.uploaded_at,
            action_item_count=len(m.action_items),
        )
        for m in meetings
    ]


@router.get("/{meeting_id}", response_model=MeetingDetail)
def get_meeting(meeting_id: UUID, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting
