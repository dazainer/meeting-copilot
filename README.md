# AI Meeting Intelligence Copilot

An AI-powered tool that ingests meeting transcripts, stores them in a vector database for semantic search, and extracts structured action items using a local LLM. Everything runs locally — no paid API keys needed.

Built by [Zain Khalil](https://github.com/dazainer) as a demonstration of production-grade RAG architecture, vector search, and applied AI engineering.

## Architecture

```
                         ┌─────────────────────────────────────┐
                         │         React + TypeScript           │
                         │        (Vite dev server)             │
                         └──────────────┬──────────────────────┘
                                        │ HTTP
                         ┌──────────────▼──────────────────────┐
                         │          FastAPI Backend              │
                         │                                      │
                         │  POST /meetings ──► Ingest Pipeline  │
                         │  POST /search   ──► Retriever        │
                         │  GET  /actions   ──► Action Items     │
                         └───┬──────────────┬──────────────────┘
                             │              │
              ┌──────────────▼──┐    ┌──────▼───────────┐
              │  PostgreSQL 16   │    │     Ollama        │
              │  + pgvector      │    │  (phi3:mini)      │
              │                  │    │                   │
              │ meetings         │    │ Action item       │
              │ chunks (384-dim) │    │ extraction via    │
              │ action_items     │    │ structured JSON   │
              └──────────────────┘    └───────────────────┘
                             │
              ┌──────────────▼──────────────┐
              │  sentence-transformers       │
              │  (all-MiniLM-L6-v2, local)   │
              │  384-dim embeddings           │
              └─────────────────────────────┘

Ingest Pipeline:  Transcript ──► Chunk (512 char, 64 overlap)
                            ──► Embed (MiniLM-L6-v2)
                            ──► Store in pgvector
                            ──► Extract action items (Ollama)
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12+, FastAPI, Uvicorn |
| Database | PostgreSQL 16 + pgvector |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) — local, no API key |
| LLM | Ollama (phi3:mini) — local, no API key |
| Eval | pytest + custom scoring harness |
| Frontend | React + TypeScript + Vite |
| Infra | Docker Compose |

## Setup

### Prerequisites

- Python 3.12+
- Node.js 18+
- Docker Desktop
- [Ollama](https://ollama.ai)

### 1. Database

```bash
docker compose up -d
```

This starts PostgreSQL 16 with pgvector on port 5433.

### 2. Backend

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
```

### 3. Ollama

```bash
ollama serve          # in a separate terminal
ollama pull phi3:mini
```

### 4. Start the backend

```bash
cd backend
uvicorn app.main:app --reload
```

API docs available at http://localhost:8000/docs

### 5. Frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard at http://localhost:5173

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/meetings` | Upload transcript — triggers chunk, embed, extract pipeline |
| `GET` | `/meetings` | List all meetings |
| `GET` | `/meetings/{id}` | Full meeting detail with chunks and action items |
| `POST` | `/search` | Semantic search across all meetings |
| `GET` | `/actions` | All action items across all meetings |
| `GET` | `/actions/meeting/{id}` | Action items for a specific meeting |
| `PATCH` | `/actions/{id}` | Update action item status or priority |
| `GET` | `/health` | Health check (DB, Ollama, embedder status) |

### Example: Upload a transcript

```bash
curl -X POST http://localhost:8000/meetings \
  -H "Content-Type: application/json" \
  -d '{"title": "Sprint Planning", "transcript": "Sarah: The API migration is priority one..."}'
```

### Example: Semantic search

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Who is handling the staging environment?", "top_k": 5}'
```

## Eval Harness

The eval suite measures retrieval precision and extraction quality using 3 synthetic test transcripts with known ground truth.

### Running evals

```bash
cd backend
pytest evals/ -v -s --tb=short
```

### Results Summary

| Metric | Score |
|--------|-------|
| Retrieval Precision@5 | **0.522** (15 queries across 3 transcripts) |
| Extraction F1 | **0.333** (19 expected action items) |
| Extraction Recall | **0.526** |
| Extraction Precision | **0.244** |

Retrieval works well — the right chunks are consistently in the top 5. Extraction F1 is limited by `phi3:mini` producing verbose or merged action items, inflating the extracted count. Switching to a larger model (e.g., `llama3.2` or `mistral`) would improve precision.

Full results: [EVAL_RESULTS.md](./EVAL_RESULTS.md)

## Sample Transcripts

Five sample transcripts are included in `sample_transcripts/` for demo purposes:

- `standup_2026_03_15.txt` — Daily standup
- `sprint_planning.txt` — Sprint planning
- `design_review.txt` — Design review
- `investor_update.txt` — Investor update
- `1on1_feedback.txt` — 1-on-1 feedback

## Credits

Built by **Zain Khalil** — CS/BBA student at University of Waterloo.

- GitHub: [dazainer](https://github.com/dazainer)
- Contact: z7khalil@uwaterloo.ca
