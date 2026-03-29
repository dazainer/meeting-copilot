import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    raw_transcript = Column(Text, nullable=False)
    uploaded_at = Column(DateTime, server_default=func.now())
    duration_minutes = Column(Integer, nullable=True)
    participant_count = Column(Integer, nullable=True)

    chunks = relationship("Chunk", back_populates="meeting", cascade="all, delete-orphan")
    action_items = relationship("ActionItem", back_populates="meeting", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    start_char = Column(Integer, nullable=False)
    end_char = Column(Integer, nullable=False)
    embedding = Column(Vector(384), nullable=False)

    meeting = relationship("Meeting", back_populates="chunks")
    source_action_items = relationship("ActionItem", back_populates="source_chunk")


class ActionItem(Base):
    __tablename__ = "action_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False)
    assignee = Column(String(255), nullable=True)
    task = Column(Text, nullable=False)
    deadline = Column(String(255), nullable=True)
    priority = Column(String(50), default="medium")
    status = Column(String(50), default="pending")
    source_chunk_id = Column(UUID(as_uuid=True), ForeignKey("chunks.id"), nullable=True)
    extracted_at = Column(DateTime, server_default=func.now())

    meeting = relationship("Meeting", back_populates="action_items")
    source_chunk = relationship("Chunk", back_populates="source_action_items")
