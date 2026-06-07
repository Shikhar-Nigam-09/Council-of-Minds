import json
from typing import List, Union, Literal, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # ---------------------------------------------------------
    # Core
    # ---------------------------------------------------------
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    CORS_ORIGINS: Union[List[str], str] = ["http://localhost:5173"]
    APP_SECRET_KEY: str

    # ---------------------------------------------------------
    # LLM & Embedding Models
    # ---------------------------------------------------------
    GROQ_API_KEY: str
    AGENT_MODEL: str = "llama-3.1-8b-instant"
    AGGREGATOR_MODEL: str = "llama-3.3-70b-versatile"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # ---------------------------------------------------------
    # Database Configuration (sqlite | postgres)
    # ---------------------------------------------------------
    DATABASE_TYPE: Literal["sqlite", "postgres"] = "sqlite"
    DATABASE_URL: str

    # ---------------------------------------------------------
    # Authentication (Supabase)
    # ---------------------------------------------------------
    SUPABASE_URL: str
    SUPABASE_ANON_KEY: str
    SUPABASE_SERVICE_ROLE_KEY: str
    SUPABASE_JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    
    # ---------------------------------------------------------
    # Storage Configuration
    # ---------------------------------------------------------
    STORAGE_TYPE: Literal["local", "supabase", "s3"] = "local"
    UPLOAD_DIR: str = "./uploads"
    SUPABASE_STORAGE_BUCKET: str = "documents"
    MAX_FILE_SIZE_MB: int = 50

    # ---------------------------------------------------------
    # Caching Configuration
    # ---------------------------------------------------------
    CACHE_ENABLED: bool = True
    CACHE_TTL_SECONDS: int = 3600
    
    # ---------------------------------------------------------
    # Vector Store Configuration
    # ---------------------------------------------------------
    VECTOR_STORE_TYPE: Literal["faiss", "qdrant"] = "faiss"
    VECTOR_STORE_PATH: str = "./vector_stores"
    QDRANT_URL: Optional[str] = None
    QDRANT_API_KEY: Optional[str] = None

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed]
            except json.JSONDecodeError:
                pass
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def clean_database_url(cls, v: str) -> str:
        """Strips Supabase's ?pgbouncer=true flag which is incompatible with asyncpg."""
        if v and "?pgbouncer=true" in v:
            return v.replace("?pgbouncer=true", "")
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()
