from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import auth, chat, collections, documents, health
from app.config import get_settings
from app.db.session import close_database, create_tables
from app.services.vector_store import close_vector_store


@asynccontextmanager
async def lifespan(_: FastAPI):
    await create_tables()
    yield
    await close_vector_store()
    await close_database()


settings = get_settings()
app = FastAPI(title="Knowledge Desk API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(collections.router, prefix="/api")
app.include_router(chat.router, prefix="/api")

static_directory = Path(__file__).resolve().parents[1] / "static"
if static_directory.is_dir():
    app.mount("/", StaticFiles(directory=static_directory, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=settings.APP_ENV == "development")
