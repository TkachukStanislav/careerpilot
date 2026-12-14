from sqlalchemy import select, func, literal_column
from langfuse import observe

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


@observe()
async def search_chunks(query: str, limit: int = 3, document_id: int | None = None):
    query_vector = await embed(query)
    distance = Chunk.embedding.cosine_distance(query_vector)
    conditions = [Chunk.embedding.is_not(None)]
    if document_id is not None:
        conditions.append(Chunk.document_id == document_id)
    async with SessionLocal() as session:
        result = await session.execute(
            select(Chunk, distance.label("distance"))
            .where(*conditions)
            .order_by(distance)
            .limit(limit)
        )
        return result.all()

async def search_chunks_by_words(query: str, limit: int = 3, document_id: int | None = None):
    words = [word.strip("?.,!:") for word in query.split()]          # питання → слова
    config = literal_column("'simple'")                              # брати слова як є
    text_words = func.to_tsvector(config, Chunk.text)                # слова шматка
    wanted = func.websearch_to_tsquery(config, " OR ".join(words))   # що шукаємо
    rank = func.ts_rank(text_words, wanted)                          # оцінка збігу

    conditions = [text_words.op("@@")(wanted)]                       # є хоч одне слово
    if document_id is not None:
        conditions.append(Chunk.document_id == document_id)

    async with SessionLocal() as session:
        result = await session.execute(
            select(Chunk, rank.label("rank")).where(*conditions).order_by(rank.desc()).limit(limit)
        )
        return result.all()

async def search_chunks_hybrid(query: str, limit: int = 3, document_id: int | None = None):
    by_meaning = await search_chunks(query, limit=10, document_id=document_id)
    by_words = await search_chunks_by_words(query, limit=10, document_id=document_id)

    scores, chunks = {}, {}                      # id → бали, id → сам шматок
    for rows in (by_meaning, by_words):
        for place, (chunk, _) in enumerate(rows, start=1):
            chunks[chunk.id] = chunk
            scores[chunk.id] = scores.get(chunk.id, 0) + 1 / (60 + place)

    best = sorted(scores, key=scores.get, reverse=True)[:limit]    # найбільші бали
    return [(chunks[i], scores[i]) for i in best]
