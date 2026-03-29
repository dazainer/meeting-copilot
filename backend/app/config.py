from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://copilot:copilot@localhost:5433/meeting_copilot"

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


settings = Settings()
