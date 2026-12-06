from sqlalchemy import select

from app.db import SessionLocal
from app.embeddings import embed
from app.models import Vacancy, Chunk


async def search_vacancies(query: str, limit: int = 3) -> list[Vacancy]:
    query_vector = await embed(query)
    async with SessionLocal() as session:
        result = await session.execute(
            select(Vacancy)
            .where(Vacancy.embedding.is_not(None))
            .order_by(Vacancy.embedding.cosine_distance(query_vector))
            .limit(limit)
        )
        return list(result.scalars())


async def search_chunks(query: str, limit: int = 3):
    query_vector = await embed(query)
    distance = Chunk.embedding.cosine_distance(query_vector)
    async with SessionLocal() as session:
        result = await session.execute(
            select(Chunk, distance.label("distance"))
            .where(Chunk.embedding.is_not(None))
            .order_by(distance)
            .limit(limit)
        )
        return result.all()