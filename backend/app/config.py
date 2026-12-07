from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    COOKIE_SECURE: bool = False
    GOOGLE_API_KEY: str
    DATABASE_URL: str | None = None
    GEMINI_CHAT_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSION: int = 3072
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "rag_user"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "rag_app"
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION: str = "documents"
    UPLOAD_DIR: str = "./data/uploads"
    MAX_UPLOAD_SIZE_MB: int = 50
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    EMBEDDING_BATCH_SIZE: int = 16
    RETRIEVAL_TOP_K: int = 5
    RETRIEVAL_SCORE_THRESHOLD: float = 0.0
    TESSERACT_CMD: str | None = None
    MAX_EMBED_RETRIES: int = 4

    @property
    def database_url(self) -> str:
        from sqlalchemy.engine import URL, make_url

        if self.DATABASE_URL:
            database_url = make_url(self.DATABASE_URL)
            if database_url.drivername == "postgresql":
                database_url = database_url.set(drivername="postgresql+asyncpg")

            if database_url.drivername == "postgresql+asyncpg":
                query = dict(database_url.query)
                # Neon uses libpq option names; asyncpg expects `ssl` and does not
                # accept `channel_binding` as a connection option.
                sslmode = query.pop("sslmode", None)
                query.pop("channel_binding", None)
                if sslmode and "ssl" not in query:
                    query["ssl"] = sslmode
                database_url = database_url.set(query=query)

            return database_url.render_as_string(hide_password=False)
        return URL.create(
            "postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        ).render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
