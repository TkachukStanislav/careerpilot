import httpx

from app.config import settings

EMBEDDING_DIM = 384


async def embed(text: str) -> list[float]:
    async with httpx.AsyncClient(base_url=settings.embeddings_url, timeout=30) as client:
        response = await client.post("/embed", json={"inputs": text})
        response.raise_for_status()
        return response.json()[0]