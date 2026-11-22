import asyncio

from app.embeddings import embed

texts = [
    "Python бекенд-розробник, FastAPI, PostgreSQL",
    "Backend engineer: Python, FastAPI, Postgres",
    "Продавець-консультант у магазин одягу",
]


def similarity(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


async def main():
    vectors = [await embed(t) for t in texts]
    print("Чисел у векторі:", len(vectors[0]))
    print("1 і 2:", round(similarity(vectors[0], vectors[1]), 2))
    print("1 і 3:", round(similarity(vectors[0], vectors[2]), 2))


asyncio.run(main())