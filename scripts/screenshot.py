import asyncio
from pathlib import Path

from google.genai import types

from app.llm import generate


async def read_vacancy(path: str) -> str:
    image = types.Part.from_bytes(data=Path(path).read_bytes(), mime_type="image/png")
    response = await generate(
        contents=[image, "Випиши з картинки текст вакансії. Нічого не вигадуй."],
        config=types.GenerateContentConfig(),
    )
    return response.text or ""


print(asyncio.run(read_vacancy("vacancy.png")))
