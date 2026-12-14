import asyncio

from sqlalchemy import delete

from app.db import SessionLocal
from app.embeddings import embed           # текст → вектор
from app.models import Chunk, Document     # таблиці
from app.search import search_chunks, search_chunks_by_words, search_chunks_hybrid

TEXTS = [
    "Помилка E1047: закінчився термін дії токена.",            # 0
    "Помилка E1074: база даних недоступна.",                   # 1
    "Помилка E1407: перевищено ліміт запитів.",                # 2
    "Помилка E4107: неправильний формат файлу.",               # 3
    "John використовує FastAPI 0.115 у платіжному сервісі.",   # 4
    "Mary використовує FastAPI 0.95 у внутрішній адмінці.",    # 5
    "Проєкт ORION-7 переносить звіти в нове сховище.",         # 6
    "Проєкт ORION-2 оновлює мобільний застосунок.",            # 7
]

CASES = [                                   # (питання, номер правильного тексту)
    ("Що означає E1047?", 0),
    ("Що означає E1074?", 1),
    ("Що означає E1407?", 2),
    ("Що означає E4107?", 3),
    ("Хто працює з FastAPI 0.115?", 4),
    ("Де використовують FastAPI 0.95?", 5),
    ("Що робить ORION-7?", 6),
    ("Що робить ORION-2?", 7),
    ("Не можу достукатись до сховища", 1),
    ("Пароль доступу більше не діє", 0),
    ("Забагато звернень за короткий час", 2),
    ("Документ не того типу", 3),
]


async def add_texts() -> int:
    async with SessionLocal() as session:
        document = Document(title="search-eval")
        session.add(document)
        await session.flush()                   # щоб з'явився document.id
        for number, text in enumerate(TEXTS):
            session.add(Chunk(document_id=document.id, position=number, text=text, embedding=await embed(text)))
        await session.commit()
        return document.id


async def remove_texts(document_id: int):       # видаляє лише те, що додали
    async with SessionLocal() as session:
        await session.execute(delete(Chunk).where(Chunk.document_id == document_id))
        await session.execute(delete(Document).where(Document.id == document_id))
        await session.commit()


async def main():
    document_id = await add_texts()
    searches = {"зміст": search_chunks, "слова": search_chunks_by_words, "гібрид": search_chunks_hybrid}
    try:
        for name, search in searches.items():
            first = top3 = 0
            for question, expected in CASES:
                rows = await search(question, limit=3, document_id=document_id)
                found = [chunk.position for chunk, _ in rows]
                first += found[:1] == [expected]      # правильний на 1-му місці
                top3 += expected in found             # правильний десь у трійці
            print(f"{name}: hit@1 {first} з {len(CASES)}, hit@3 {top3} з {len(CASES)}")
    finally:
        await remove_texts(document_id)               # прибрати навіть після помилки


asyncio.run(main())
