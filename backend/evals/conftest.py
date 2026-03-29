import json
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.database import SessionLocal, init_db
from app.models import Meeting, Chunk, ActionItem
from app.services.chunker import chunk_transcript
from app.services.embedder import embed_texts
from evals.reporting import write_eval_results

TEST_DATA_DIR = Path(__file__).parent / "test_data"


@pytest.fixture(scope="session")
def db():
    """Provide a DB session for the entire test session, with cleanup."""
    init_db()
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="session")
def ingested_transcripts(db: Session):
    """Ingest all 3 test transcripts and return metadata.

    Returns a dict keyed by transcript number (1, 2, 3) with:
      - meeting_id, title, chunks (list of Chunk ORM objects)
    """
    db.rollback()

    # Clean up any prior eval data
    db.query(ActionItem).delete()
    db.query(Chunk).delete()
    db.query(Meeting).delete()
    db.commit()

    results = {}
    for i in range(1, 4):
        transcript_path = TEST_DATA_DIR / f"transcript_0{i}.txt"
        text = transcript_path.read_text()
        title = f"Eval Transcript {i}"

        # Create meeting
        meeting = Meeting(title=title, raw_transcript=text)
        db.add(meeting)
        db.flush()

        # Chunk and embed
        raw_chunks = chunk_transcript(text)
        texts = [c["content"] for c in raw_chunks]
        embeddings = embed_texts(texts)

        stored_chunks = []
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
            stored_chunks.append(chunk)

        db.flush()
        results[i] = {
            "meeting_id": meeting.id,
            "title": title,
            "chunks": stored_chunks,
        }

    db.commit()
    return results


def load_queries(transcript_num: int) -> list[dict]:
    """Load query test cases for a given transcript."""
    path = TEST_DATA_DIR / f"transcript_0{transcript_num}_queries.json"
    return json.loads(path.read_text())


def load_expected(transcript_num: int) -> dict:
    """Load expected action items for a given transcript."""
    path = TEST_DATA_DIR / f"transcript_0{transcript_num}_expected.json"
    return json.loads(path.read_text())


def pytest_sessionfinish(session, exitstatus):
    """Persist the latest eval snapshot after the pytest session completes."""
    write_eval_results()
