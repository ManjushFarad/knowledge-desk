from fastapi import APIRouter
from sqlalchemy import text

from app.config import get_settings
from app.db.session import SessionFactory
from app.services.vector_store import client as qdrant

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health() -> dict:
    services = {"api": "ok", "postgres": "unavailable", "qdrant": "unavailable", "gemini": "configured" if get_settings().GOOGLE_API_KEY else "missing"}
    try:
        async with SessionFactory() as session:
            await session.execute(text("SELECT 1"))
        services["postgres"] = "ok"
    except Exception:
        pass
    try:
        await qdrant.get_collections()
        services["qdrant"] = "ok"
    except Exception:
        pass
    return {"status": "ok" if all(value in {"ok", "configured"} for value in services.values()) else "degraded", "services": services}
