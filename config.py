
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    # Project
    PROJECT_NAME: str = "IntelliDocs Engine"
    DEBUG: bool = False

    # Hugging Face
    HF_TOKEN: str = ""

    # MongoDB
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB: str = "intellidocs"

    # LLM provider
    GROQ_API_KEY: str
    OPENAI_API_KEY: Optional[str] = None
    

    # Models
    # Keep this consistent with services/vector_db.py.
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"
    LLM_MODEL: str = "openai/gpt-oss-20b"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()

