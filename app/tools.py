from app.search import search_vacancies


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