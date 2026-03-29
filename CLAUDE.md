# AI Meeting Intelligence Copilot

## Project Overview
An AI-powered tool that ingests meeting transcripts, stores them in a vector database for semantic search, extracts structured action items using a local LLM, and provides a clean API + dashboard to query meetings and track follow-ups. Built to demonstrate production-grade RAG architecture, vector search, and applied AI engineering.

**Owner**: Zain Khalil — CS/BBA student at University of Waterloo
**GitHub**: https://github.com/dazainer/meeting-copilot
**Contact**: z7khalil@uwaterloo.ca

## Tech Stack
- **Backend**: Python 3.12+, FastAPI, Uvicorn
- **Database**: PostgreSQL 16 + pgvector extension
- **Embeddings**: sentence-transformers (all-MiniLM-L6-v2) — runs locally, no API key needed
- **LLM Inference**: Ollama (mistral or llama3.2) — local, free, no API key
- **Eval Framework**: pytest + custom scoring harness
- **Frontend**: React + TypeScript + Vite (simple dashboard, not the focus)
- **Containerization**: Docker Compose for PostgreSQL + pgvector

## Architecture

```
meeting-copilot/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry point
│   │   ├── config.py            # Settings (DB URL, model names, chunk sizes)
│   │   ├── models.py            # SQLAlchemy models (Meeting, Chunk, ActionItem)
│   │   ├── database.py          # DB session, engine, pgvector setup
│   │   ├── routers/
│   │   │   ├── meetings.py      # POST /meetings (upload), GET /meetings, GET /meetings/{id}
│   │   │   ├── search.py        # POST /search (semantic query)
│   │   │   └── actions.py       # GET /actions, GET /actions/meeting/{id}
│   │   ├── services/
│   │   │   ├── chunker.py       # Split transcript into overlapping chunks
│   │   │   ├── embedder.py      # Generate embeddings via sentence-transformers
│   │   │   ├── retriever.py     # Vector similarity search via pgvector
│   │   │   ├── extractor.py     # Action item extraction via Ollama
│   │   │   └── pipeline.py      # Orchestrates: ingest → chunk → embed → store → extract
│   │   └── schemas.py           # Pydantic request/response models
│   ├── evals/
│   │   ├── test_data/
│   │   │   ├── transcript_01.txt
│   │   │   ├── transcript_01_expected.json
│   │   │   ├── transcript_02.txt
│   │   │   ├── transcript_02_expected.json
│   │   │   └── transcript_03.txt
│   │   ├── eval_retrieval.py    # Tests: does search return relevant chunks?
│   │   ├── eval_extraction.py   # Tests: does extraction match expected action items?
│   │   ├── scoring.py           # Precision, recall, F1 for action items
│   │   └── conftest.py          # Pytest fixtures (DB session, test data loader)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── alembic/                 # DB migrations (optional but nice)
│       └── ...
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── UploadPanel.tsx       # Drag-and-drop transcript upload
│   │   │   ├── SearchBar.tsx         # Semantic search input
│   │   │   ├── SearchResults.tsx     # Display retrieved chunks with highlights
│   │   │   ├── MeetingList.tsx       # List of uploaded meetings
│   │   │   ├── MeetingDetail.tsx     # Single meeting view with action items
│   │   │   └── ActionItemsTable.tsx  # All action items across meetings
│   │   ├── api.ts                    # Fetch wrappers for backend endpoints
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml           # PostgreSQL + pgvector
├── sample_transcripts/          # 5-10 sample meeting transcripts for demo
│   ├── standup_2026_03_15.txt
│   ├── sprint_planning.txt
│   ├── design_review.txt
│   ├── investor_update.txt
│   └── 1on1_feedback.txt
├── CLAUDE.md                    # This file
├── EVAL_RESULTS.md              # Auto-generated eval results
└── README.md                    # Setup instructions, architecture diagram, demo GIF
```

## Database Schema

```sql
-- Enable pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Meetings table
CREATE TABLE meetings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    raw_transcript TEXT NOT NULL,
    uploaded_at TIMESTAMP DEFAULT NOW(),
    duration_minutes INTEGER,
    participant_count INTEGER
);

-- Chunks table (for RAG retrieval)
CREATE TABLE chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    start_char INTEGER NOT NULL,
    end_char INTEGER NOT NULL,
    embedding vector(384) NOT NULL  -- MiniLM-L6-v2 outputs 384-dim vectors
);

-- Action items extracted by LLM
CREATE TABLE action_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
    assignee VARCHAR(255),
    task TEXT NOT NULL,
    deadline VARCHAR(255),          -- Free text ("by Friday", "end of sprint", etc.)
    priority VARCHAR(50) DEFAULT 'medium',  -- low, medium, high
    status VARCHAR(50) DEFAULT 'pending',   -- pending, in_progress, done
    source_chunk_id UUID REFERENCES chunks(id),
    extracted_at TIMESTAMP DEFAULT NOW()
);

-- Index for vector similarity search
CREATE INDEX ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

## Core Pipeline

### 1. Ingest
- Accept transcript as plain text via POST /meetings
- Store raw transcript in meetings table
- Return meeting_id

### 2. Chunk
- Split transcript into overlapping chunks
- Chunk size: 512 characters, overlap: 64 characters
- Track character offsets (start_char, end_char) for source attribution
- Strategy: split on sentence boundaries when possible, fall back to character split

### 3. Embed
- Load sentence-transformers model (all-MiniLM-L6-v2) — ~80MB, runs on CPU
- Generate 384-dimensional embeddings for each chunk
- Batch process chunks (batch size: 32)
- Store embeddings in chunks table via pgvector

### 4. Retrieve (semantic search)
- User submits a natural language query via POST /search
- Embed the query with the same model
- Use pgvector cosine similarity to find top-k most relevant chunks (default k=5)
- Return chunks with similarity scores and meeting metadata

### 5. Extract (action items)
- After ingestion, send each chunk (or groups of related chunks) to Ollama
- Prompt template:

```
You are an AI assistant that extracts action items from meeting transcripts.
Given the following meeting transcript excerpt, extract all action items.
For each action item, provide:
- assignee: who is responsible (or "unassigned" if unclear)
- task: what needs to be done
- deadline: when it's due (or "none" if not specified)
- priority: low, medium, or high based on context

Respond ONLY with a JSON array. No other text.

Transcript:
{chunk_text}

JSON:
```

- Parse the JSON response, validate with Pydantic
- Retry up to 2 times if JSON parsing fails
- Store validated action items in action_items table

## API Endpoints

### Meetings
- `POST /meetings` — Upload transcript (multipart form or JSON body with text)
  - Triggers full pipeline: chunk → embed → extract
  - Returns: meeting_id, chunk_count, action_item_count
- `GET /meetings` — List all meetings (id, title, uploaded_at, action_item_count)
- `GET /meetings/{id}` — Full meeting detail with chunks and action items

### Search
- `POST /search` — Semantic search across all meetings
  - Body: `{ "query": "What did we decide about the API redesign?", "top_k": 5 }`
  - Returns: ranked chunks with similarity scores, meeting titles, source text

### Action Items
- `GET /actions` — All action items across all meetings, sorted by extracted_at
- `GET /actions/meeting/{id}` — Action items for a specific meeting
- `PATCH /actions/{id}` — Update status (pending → in_progress → done)

## Eval Harness

### Test Data
Create 3 synthetic but realistic meeting transcripts (500-1000 words each) with known action items baked in. Store expected outputs as JSON:

```json
{
  "transcript_file": "transcript_01.txt",
  "expected_action_items": [
    {
      "assignee": "Sarah",
      "task": "Update the API documentation for v2 endpoints",
      "deadline": "by Friday",
      "priority": "high"
    },
    {
      "assignee": "Mike",
      "task": "Set up staging environment for load testing",
      "deadline": "end of sprint",
      "priority": "medium"
    }
  ]
}
```

### Retrieval Eval (eval_retrieval.py)
- For each test transcript, run 3-5 semantic queries with known relevant chunks
- Measure: precision@5 (of top 5 results, how many are actually relevant?)
- Target: >0.6 precision@5

### Extraction Eval (eval_extraction.py)
- Ingest each test transcript through the full pipeline
- Compare extracted action items against expected ones
- Scoring (scoring.py):
  - **Task match**: fuzzy string similarity (>0.7 = match) between extracted and expected task descriptions
  - **Assignee match**: exact string match (case-insensitive)
  - **Precision**: correct extractions / total extractions
  - **Recall**: correct extractions / total expected
  - **F1**: harmonic mean of precision and recall
- Target: >0.5 F1 (realistic for local LLMs on this task)

### Running Evals
```bash
cd backend
pytest evals/ -v --tb=short | tee ../EVAL_RESULTS.md
```

## Configuration (config.py)

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://copilot:copilot@localhost:5432/meeting_copilot"

    # Embedding model
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dim: int = 384

    # Chunking
    chunk_size: int = 512
    chunk_overlap: int = 64

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "phi3:mini"

    # Retrieval
    default_top_k: int = 5

    class Config:
        env_file = ".env"
```

## Sample Transcript Format

Plain text, conversational:

```
Sprint Planning — March 15, 2026
Participants: Sarah, Mike, Zain, Priya

Sarah: Okay let's go through the backlog. The API v2 migration is our top priority this sprint.

Mike: I can take the database schema changes. I'll need the staging environment set up first though.

Sarah: Good point. Mike, can you set up staging for load testing by end of sprint? And Zain, you'll handle the endpoint migration?

Zain: Yeah, I'll start with the auth endpoints since those are the most critical. Should have them done by Wednesday.

Priya: I'll update the API docs once the endpoints are finalized. Can I get them by Thursday so I can have docs ready by Friday?

Sarah: Perfect. So to summarize — Mike on staging, Zain on auth endpoints by Wednesday, Priya on docs by Friday. Let's also make sure we have integration tests before we merge anything.

Zain: I'll add integration tests for the auth flow. Should be part of the same PR.

Sarah: Great. Any blockers? No? Let's do it.
```

## Resume Description (for when it's done)

```
AI Meeting Intelligence Copilot | Python, FastAPI, PostgreSQL, pgvector, Ollama, sentence-transformers
• Built a RAG pipeline that ingests meeting transcripts, generates embeddings with sentence-transformers,
  and stores them in PostgreSQL + pgvector for semantic similarity search across meetings
• Designed an action item extraction system using local LLM inference via Ollama with structured JSON
  output, Pydantic validation, and automated retry logic
• Implemented an evaluation harness with 3 test transcripts measuring retrieval precision@5 and
  extraction F1 score, achieving [X] retrieval precision and [X] extraction F1
• Exposed 7 REST endpoints via FastAPI for transcript upload, semantic search, and action item
  management with a React + TypeScript dashboard frontend
```

## Development Phases
1. **Database + Models** (Phase 1): Docker Compose, PostgreSQL + pgvector, SQLAlchemy models, Alembic migrations
2. **Chunking + Embedding** (Phase 2): Text chunker, sentence-transformers embedder, store in pgvector
3. **Retrieval** (Phase 3): Semantic search endpoint, query embedding, cosine similarity via pgvector
4. **Extraction** (Phase 4): Ollama integration, prompt template, JSON parsing, action item storage
5. **Eval Harness** (Phase 5): Test transcripts, retrieval eval, extraction eval, scoring
6. **API + Frontend** (Phase 6): All REST endpoints, React dashboard
7. **Polish** (Phase 7): README, demo GIF, sample transcripts, error handling

## Important Notes
- Everything runs locally — no paid API keys needed. This is intentional for the resume signal.
- The eval harness is NOT optional — it's what separates this from a toy project. Ship it with real numbers.
- Keep the frontend simple. The backend and eval harness are what matter for backend/AI roles.
- pgvector cosine similarity is the core retrieval mechanism — don't overcomplicate with hybrid search.
- Ollama must be running locally (`ollama serve` + `ollama pull mistral`) before starting the backend.
- sentence-transformers downloads the model on first run (~80MB). Cache it.
