import asyncio
import random
from typing import Literal

from google import genai
from google.genai import types

from app.config import get_settings

TaskType = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]


class GeminiEmbeddings:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = genai.Client(api_key=self.settings.GOOGLE_API_KEY)

    def _embed(self, texts: list[str], task_type: TaskType) -> list[list[float]]:
        response = self.client.models.embed_content(
            model=self.settings.GEMINI_EMBEDDING_MODEL,
            contents=texts,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        return [list(item.values) for item in response.embeddings or []]

    async def embed(self, texts: list[str], task_type: TaskType) -> list[list[float]]:
        vectors: list[list[float]] = []
        size = self.settings.EMBEDDING_BATCH_SIZE
        for start in range(0, len(texts), size):
            batch = texts[start : start + size]
            for attempt in range(self.settings.MAX_EMBED_RETRIES + 1):
                try:
                    result = await asyncio.to_thread(self._embed, batch, task_type)
                    if len(result) != len(batch):
                        raise RuntimeError("Gemini returned an unexpected number of embeddings")
                    vectors.extend(result)
                    break
                except Exception:
                    if attempt >= self.settings.MAX_EMBED_RETRIES:
                        raise
                    await asyncio.sleep(min(2**attempt, 12) + random.random())
        return vectors


embeddings = GeminiEmbeddings()
