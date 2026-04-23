from functools import lru_cache

from pydantic import AnyHttpUrl, Field, computed_field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="AI Study Assistant API", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_debug: bool = Field(default=False, alias="APP_DEBUG")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")

    backend_cors_origins: list[str] = Field(
        default_factory=list,
        alias="BACKEND_CORS_ORIGINS"
    )

    database_url: str = Field(alias="DATABASE_URL")

    supabase_url: AnyHttpUrl = Field(alias="SUPABASE_URL")
    supabase_jwt_secret: str = Field(alias="SUPABASE_JWT_SECRET")
    supabase_jwt_algorithm: str = Field(
        default="HS256",
        alias="SUPABASE_JWT_ALGORITHM"
    )
    supabase_jwt_audience: str = Field(
        default="authenticated",
        alias="SUPABASE_JWT_AUDIENCE"
    )
    supabase_service_role_key: str = Field(alias="SUPABASE_SERVICE_ROLE_KEY")
    supabase_storage_bucket: str = Field(
        default="documents",
        alias="SUPABASE_STORAGE_BUCKET"
    )

    default_rate_limit: str = Field(
        default="100/minute",
        alias="DEFAULT_RATE_LIMIT"
    )

    auto_create_tables: bool = Field(
        default=False,
        alias="AUTO_CREATE_TABLES"
    )

    embedding_dimension: int = Field(
        default=384,
        alias="EMBEDDING_DIMENSION"
    )

    embedding_model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="EMBEDDING_MODEL_NAME",
    )

    embedding_batch_size: int = Field(
        default=32,
        alias="EMBEDDING_BATCH_SIZE"
    )

    max_upload_size_bytes: int = Field(
        default=20 * 1024 * 1024,
        alias="MAX_UPLOAD_SIZE_BYTES"
    )

    document_chunk_size: int = Field(
        default=500,
        alias="DOCUMENT_CHUNK_SIZE"
    )

    document_chunk_overlap: int = Field(
        default=100,
        alias="DOCUMENT_CHUNK_OVERLAP"
    )

    document_processing_max_retries: int = Field(
        default=3,
        alias="DOCUMENT_PROCESSING_MAX_RETRIES"
    )

    # ✅ GROQ SETTINGS
    groq_api_key: str = Field(alias="GROQ_API_KEY")
    groq_model: str = Field(
        default="llama-3.3-70b-versatile",
        alias="GROQ_MODEL"
    )
    groq_api_base_url: str = Field(
        default="https://api.groq.com/openai/v1",
        alias="GROQ_API_BASE_URL"
    )
    groq_timeout_seconds: int = Field(
        default=60,
        alias="GROQ_TIMEOUT_SECONDS"
    )

    rag_top_k: int = Field(default=6, alias="RAG_TOP_K")
    chat_history_limit: int = Field(default=10, alias="CHAT_HISTORY_LIMIT")
    rag_max_context_chars: int = Field(default=12000, alias="RAG_MAX_CONTEXT_CHARS")
    quiz_context_max_chars: int = Field(default=16000, alias="QUIZ_CONTEXT_MAX_CHARS")
    summary_context_max_chars: int = Field(default=18000, alias="SUMMARY_CONTEXT_MAX_CHARS")
    activity_history_limit: int = Field(default=50, alias="ACTIVITY_HISTORY_LIMIT")

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @computed_field
    @property
    def supabase_issuer(self) -> str:
        return f"{str(self.supabase_url).rstrip('/')}/auth/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()


# ✅ IMPORTANT LINE (ye missing tha)
settings = get_settings()