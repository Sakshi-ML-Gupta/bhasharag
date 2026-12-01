# config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
import os


class Settings(BaseSettings):
    # Project
    PROJECT_NAME: str = "BhashaRAG Engine"
    DEBUG: bool = False

    # Hugging Face
    HF_TOKEN: str = ""

    # MongoDB
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB: str = "intellidocs"

    # LLM provider
    GROQ_API_KEY: str = ""
    OPENAI_API_KEY: Optional[str] = None
    DATALAB_API_KEY: Optional[str] = None

    # Models
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"
    EMBED_DIM: int = 384
    LLM_MODEL: str = "openai/gpt-oss-20b"

    # Chunking Defaults (Optimized for high boundary precision and semantic coherence)
    CHUNK_MAX_WORDS: int = 240
    CHUNK_OVERLAP_WORDS: int = 40
    MIN_CHUNK_WORDS: int = 4
    MAX_OCR_BLOCK_WORDS: int = 600
    MAX_TABLE_BLOCK_WORDS: int = 400

    # Retrieval & RRF Fusion (Tuned for multi-script Indic and technical section queries)
    DENSE_WEIGHT: float = 0.50
    SECTION_ANCHOR_WEIGHT: float = 2.5
    NEIGHBOR_BOOST: float = 0.5
    OVERLAP_WEIGHT: float = 0.20
    RRF_K: int = 60
    BM25_TOP_N: int = 50
    DENSE_POOL_FACTOR: int = 4
    DENSE_POOL_MIN: int = 50

    # Search Limits (Fewer tokens = lower latency, high precision)
    SEARCH_LIMIT_BASE: int = 6
    SEARCH_LIMIT_ENUMERATIVE: int = 8
    SEARCH_LIMIT_PER_SECTION: int = 2
    SEARCH_LIMIT_MAX: int = 10

    # Context Budget & Token Optimization
    # 10500 characters (~2600 tokens) prevents mid-chunk truncation of tables, code, and subsections
    CTX_CHAR_BUDGET: int = 10500
    MIN_CHUNK_CHARS: int = 1200
    MIN_RELEVANCE_SCORE: float = 0.10
    DEDUPE_JACCARD: float = 0.80
    MAX_COMPLETION_TOKENS: int = 750
    MAX_COMPLETION_TOKENS_EXPANDED: int = 1000
    CACHE_MAX: int = 1024

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
