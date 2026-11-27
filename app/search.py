from sqlalchemy import select

from app.db import SessionLocal
from app.embeddings import embed
from app.models import Vacancy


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