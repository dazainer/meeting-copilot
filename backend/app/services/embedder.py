from sentence_transformers import SentenceTransformer

from app.config import settings

_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        try:
            _model = SentenceTransformer(settings.embedding_model)
        except OSError as e:
            raise RuntimeError(
                "Embedding model not found. It will be downloaded on first use."
            ) from e
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Batch embed multiple texts. Returns list of 384-dim vectors."""
    model = _get_model()
    embeddings = model.encode(texts, batch_size=32, show_progress_bar=False)
    return embeddings.tolist()


def embed_query(query: str) -> list[float]:
    """Embed a single search query."""
    return embed_texts([query])[0]
