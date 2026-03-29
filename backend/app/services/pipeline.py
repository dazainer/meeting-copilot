from sqlalchemy.orm import Session

from app.models import Meeting, Chunk
from app.services.chunker import chunk_transcript
from app.services.embedder import embed_texts
from app.services.extractor import extract_action_items


def ingest_meeting(title: str, transcript: str, db: Session) -> dict:
    """Ingest a meeting transcript: create record, chunk, embed, store."""
    # Create meeting record
    meeting = Meeting(title=title, raw_transcript=transcript)
    db.add(meeting)
    db.flush()  # Get the meeting.id without committing

    # Chunk the transcript
    raw_chunks = chunk_transcript(transcript)
    if not raw_chunks:
        db.commit()
        return {"meeting_id": meeting.id, "chunk_count": 0}

    # Batch embed all chunks
    texts = [c["content"] for c in raw_chunks]
    embeddings = embed_texts(texts)

    # Store chunks with embeddings
    for raw, embedding in zip(raw_chunks, embeddings):
        chunk = Chunk(
            meeting_id=meeting.id,
            content=raw["content"],
            chunk_index=raw["chunk_index"],
            start_char=raw["start_char"],
            end_char=raw["end_char"],
            embedding=embedding,
        )
        db.add(chunk)

    db.flush()

    # Extract action items via LLM
    # Build chunk dicts with DB ids for source attribution
    stored_chunks = (
        db.query(Chunk)
        .filter(Chunk.meeting_id == meeting.id)
        .order_by(Chunk.chunk_index)
        .all()
    )
    chunk_dicts = [{"id": c.id, "content": c.content} for c in stored_chunks]
    action_count = extract_action_items(chunk_dicts, meeting.id, db)

    return {
        "meeting_id": meeting.id,
        "chunk_count": len(raw_chunks),
        "action_item_count": action_count,
    }
