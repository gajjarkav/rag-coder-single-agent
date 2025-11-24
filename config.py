from pydantic_settings import BaseSettings
from typing import Optional, ClassVar
from pathlib import Path
import os

class Settings(BaseSettings):
    # llm configuration
    API_KEY : Optional[str] = None
    BASE_URL : Optional[str] = None
    MODEL : Optional[str] = "z-ai/glm-4.5-air:free"

    # embedding model configuration
    # here i am using hf local lightweight model
    EMBEDDING_MODEL : ClassVar[str] = "sentence-transformers/all-MiniLM-L6-v2"
    BASE_DIR : ClassVar[Path] = Path(__file__).resolve().parent
    DATA_DIR : ClassVar[str] = os.path.join(BASE_DIR, "data")
    DB_DIR : ClassVar[str] = os.path.join(BASE_DIR, "chroma_db")
    CHUNK_SIZE : ClassVar[int] = 1000
    CHUNK_OVERLAP : ClassVar[int] = 200

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

settings = Settings()

