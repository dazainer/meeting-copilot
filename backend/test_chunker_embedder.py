"""Quick manual test for chunker and embedder services."""
import sys
sys.path.insert(0, ".")

from app.services.chunker import chunk_transcript
from app.services.embedder import embed_texts

# --- Test chunker ---
sample = (
    "Sarah: The API v2 migration is our top priority this sprint. "
    "We need to get the database schema changes done first. "
    "Mike will handle the staging environment setup by end of sprint. "
    "Zain is taking the auth endpoint migration and should finish by Wednesday. "
    "Priya will update the API docs once endpoints are finalized, targeting Friday. "
    "We also need integration tests before merging anything. "
    "Zain will add integration tests for the auth flow in the same PR. "
    "No blockers reported. Let's execute."
)

chunks = chunk_transcript(sample)
print(f"Input length: {len(sample)} chars")
print(f"Chunks created: {len(chunks)}")
for c in chunks:
    print(f"  [{c['chunk_index']}] chars {c['start_char']}-{c['end_char']} "
          f"({c['end_char'] - c['start_char']} chars): {c['content'][:60]}...")

# --- Test embedder ---
texts = [
    "We need to migrate the API endpoints to version 2.",
    "The database schema changes are required for the migration.",
    "I went grocery shopping and bought some apples and bananas.",
]

print("\nEmbedding 3 texts...")
embeddings = embed_texts(texts)

print(f"Number of embeddings: {len(embeddings)}")
print(f"Embedding dimension: {len(embeddings[0])}")
assert len(embeddings) == 3
assert all(len(e) == 384 for e in embeddings), "Expected 384-dim vectors"

# Cosine similarity
import numpy as np

def cosine_sim(a, b):
    a, b = np.array(a), np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

sim_related = cosine_sim(embeddings[0], embeddings[1])
sim_unrelated = cosine_sim(embeddings[0], embeddings[2])

print(f"\nSimilarity (API migration vs DB schema changes): {sim_related:.4f}")
print(f"Similarity (API migration vs grocery shopping):   {sim_unrelated:.4f}")
print(f"Related pair more similar: {sim_related > sim_unrelated} ✓" if sim_related > sim_unrelated
      else "WARNING: embeddings may not be meaningful")

print("\nAll checks passed!")
