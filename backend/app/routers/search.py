from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import SearchRequest, SearchResponse, SearchResult
from app.services.retriever import search_chunks

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
def search(body: SearchRequest, db: Session = Depends(get_db)):
    results = search_chunks(body.query, db, top_k=body.top_k)
    return SearchResponse(
        query=body.query,
        results=[
            SearchResult(
                chunk_id=r["chunk_id"],
                meeting_id=r["meeting_id"],
                meeting_title=r["meeting_title"],
                content=r["content"],
                similarity=r["similarity"],
            )
            for r in results
        ],
    )
