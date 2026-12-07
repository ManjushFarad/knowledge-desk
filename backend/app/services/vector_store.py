import hashlib
import uuid

from qdrant_client import AsyncQdrantClient, models

from app.config import get_settings

settings = get_settings()
client = AsyncQdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY or None)


def _physical_name(workspace_id: uuid.UUID, name: str) -> str:
    suffix = hashlib.sha256(name.encode()).hexdigest()[:12]
    return f"w_{workspace_id.hex}_{suffix}"


async def ensure_collection(workspace_id: uuid.UUID, name: str) -> str:
    physical_name = _physical_name(workspace_id, name)
    names = {item.name for item in (await client.get_collections()).collections}
    if physical_name not in names:
        await client.create_collection(
            collection_name=physical_name,
            vectors_config=models.VectorParams(size=settings.EMBEDDING_DIMENSION, distance=models.Distance.COSINE),
        )
        await client.create_payload_index(
            collection_name=physical_name,
            field_name="document_id",
            field_schema=models.PayloadSchemaType.KEYWORD,
        )
    return physical_name


def _point_id(document_id: str, index: int, text: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{document_id}:{index}:{text}"))


async def existing_chunk_indexes(workspace_id: uuid.UUID, collection: str, document_id: str, chunks: list[str]) -> set[int]:
    physical_name = await ensure_collection(workspace_id, collection)
    point_ids = [_point_id(document_id, index, text) for index, text in enumerate(chunks)]
    points = await client.retrieve(collection_name=physical_name, ids=point_ids, with_payload=False, with_vectors=False)
    existing_ids = {str(point.id) for point in points}
    return {index for index, point_id in enumerate(point_ids) if point_id in existing_ids}


async def add_chunks(
    workspace_id: uuid.UUID,
    collection: str,
    document_id: str,
    filename: str,
    chunks: list[str],
    vectors: list[list[float]],
    indexes: list[int],
) -> None:
    physical_name = await ensure_collection(workspace_id, collection)
    points = [
        models.PointStruct(
            id=_point_id(document_id, index, text),
            vector=vector,
            payload={"document_id": document_id, "filename": filename, "chunk_index": index, "text": text},
        )
        for index, text, vector in zip(indexes, chunks, vectors, strict=True)
    ]
    if points:
        await client.upsert(collection_name=physical_name, points=points, wait=True)


async def search(workspace_id: uuid.UUID, collection: str, vector: list[float], limit: int, threshold: float) -> list:
    physical_name = await ensure_collection(workspace_id, collection)
    hits = await client.query_points(
        collection_name=physical_name,
        query=vector,
        limit=limit,
        with_payload=True,
        score_threshold=threshold if threshold > 0 else None,
    )
    return hits.points


async def delete_document(workspace_id: uuid.UUID, collection: str, document_id: str) -> None:
    physical_name = await ensure_collection(workspace_id, collection)
    await client.delete(
        collection_name=physical_name,
        points_selector=models.FilterSelector(
            filter=models.Filter(must=[models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id))])
        ),
        wait=True,
    )


async def collection_stats(workspace_id: uuid.UUID, name: str) -> dict:
    physical_name = await ensure_collection(workspace_id, name)
    info = await client.get_collection(physical_name)
    return {"name": name, "points_count": info.points_count or 0, "status": str(info.status)}


async def create_named_collection(workspace_id: uuid.UUID, name: str) -> None:
    await ensure_collection(workspace_id, name)


async def remove_collection(workspace_id: uuid.UUID, name: str) -> None:
    if name == settings.QDRANT_COLLECTION:
        raise ValueError("The default collection cannot be deleted")
    await client.delete_collection(_physical_name(workspace_id, name))


async def close_vector_store() -> None:
    await client.close()
