import asyncio

from app.db import SessionLocal
from app.embeddings import embed
from app.models import Vacancy
from app.search import search_vacancies

VACANCIES = [
    ("Python Backend Developer", "Acme", "FastAPI, PostgreSQL, Redis, Docker"),
    ("Frontend Developer", "Pixel", "React, TypeScript, CSS"),
    ("ML Engineer", "DataLab", "Python, PyTorch, моделі машинного навчання"),
    ("Продавець-консультант", "Модний дім", "Робота з клієнтами в магазині одягу"),
]


async def main():
    async with SessionLocal() as session:
        for title, company, description in VACANCIES:
            vacancy = Vacancy(
                title=title,
                company=company,
                description=description,
                embedding=await embed(f"{title}. {description}"),
            )
            session.add(vacancy)
        await session.commit()

    for vacancy in await search_vacancies("бекенд на Python з базами даних"):
        print(vacancy.title, "-", vacancy.company)


asyncio.run(main())