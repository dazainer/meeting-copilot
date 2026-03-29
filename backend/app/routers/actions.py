from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ActionItem
from app.schemas import ActionItemResponse, ActionItemUpdate

router = APIRouter(prefix="/actions", tags=["actions"])


@router.get("", response_model=list[ActionItemResponse])
def list_actions(db: Session = Depends(get_db)):
    items = db.query(ActionItem).order_by(ActionItem.extracted_at.desc()).all()
    return items


@router.get("/meeting/{meeting_id}", response_model=list[ActionItemResponse])
def list_meeting_actions(meeting_id: UUID, db: Session = Depends(get_db)):
    items = (
        db.query(ActionItem)
        .filter(ActionItem.meeting_id == meeting_id)
        .order_by(ActionItem.extracted_at.desc())
        .all()
    )
    return items


@router.patch("/{action_id}", response_model=ActionItemResponse)
def update_action(action_id: UUID, body: ActionItemUpdate, db: Session = Depends(get_db)):
    item = db.query(ActionItem).filter(ActionItem.id == action_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Action item not found")

    if body.status is not None:
        item.status = body.status
    if body.priority is not None:
        item.priority = body.priority

    db.commit()
    db.refresh(item)
    return item
