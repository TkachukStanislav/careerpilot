from app.search import search_vacancies
from app.db import SessionLocal
from app.models import Vacancy

async def find_vacancies(query: str, limit: int = 3) -> list[dict]:
    """Шукає вакансії в базі за змістом запиту.

    Args:
        query: Що шукаємо, наприклад "бекенд на Python".
        limit: Скільки вакансій повернути.
    """
    vacancies = await search_vacancies(query=query, limit=limit)
    result = []
    for vacancy in vacancies:
        result.append(
            {
                "id": vacancy.id,
                "title": vacancy.title,
                "company": vacancy.company,
                "description": vacancy.description,
            }
        )
    return result


async def get_vacancy_details(vacancy_id: int) -> dict:
    """Повертає повну інформацію про вакансію за її номером (id).

    Args:
        vacancy_id: Номер вакансії, який повернув пошук.
    """
    async with SessionLocal() as session:
        vacancy = await session.get(Vacancy, vacancy_id)
    if vacancy is None:
        return {"error": "Вакансію не знайдено"}
    return {
        "id": vacancy.id,
        "title": vacancy.title,
        "company": vacancy.company,
        "description": vacancy.description,
    }