from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.embedder import embed_query


def search_chunks(query: str, db: Session, top_k: int = 5) -> list[dict]:
    """Embed query and find top_k most similar chunks via pgvector cosine distance."""
    query_embedding = embed_query(query)

    sql = text("""
        SELECT c.id, c.meeting_id, c.content, c.chunk_index, c.start_char, c.end_char,
               m.title AS meeting_title,
               1 - (c.embedding <=> :query_vec) AS similarity
        FROM chunks c
        JOIN meetings m ON c.meeting_id = m.id
        ORDER BY c.embedding <=> :query_vec
        LIMIT :k
    """)

    rows = db.execute(sql, {"query_vec": str(query_embedding), "k": top_k}).fetchall()

    return [
        {
            "chunk_id": row.id,
            "meeting_id": row.meeting_id,
            "meeting_title": row.meeting_title,
            "content": row.content,
            "chunk_index": row.chunk_index,
            "similarity": float(row.similarity),
        }
        for row in rows
    ]
