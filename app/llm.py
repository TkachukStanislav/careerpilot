from google import genai

from app.config import settings
from app.db import SessionLocal
from app.models import UsageLog

client = genai.Client(api_key=settings.gemini_api_key)

# Орієнтовні комерційні тарифи за 1 млн токенів (USD) для аналітики витрат
MODEL_PRICING = {
    "gemini-3.5-flash-lite": {"input": 0.30, "output": 2.50}
}


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    rates = MODEL_PRICING.get(model, {"input": 0.15, "output": 0.60})
    cost = (input_tokens / 1_000_000) * rates["input"] + (
        output_tokens / 1_000_000
    ) * rates["output"]
    return round(cost, 6)


async def generate_text(prompt: str, endpoint: str = "general") -> str:
    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
    )

    usage = response.usage_metadata
    input_tokens = (usage.prompt_token_count or 0) if usage else 0
    output_tokens = 0
    if usage:
        answer = usage.candidates_token_count or 0
        thoughts = usage.thoughts_token_count or 0
        output_tokens = answer + thoughts
    cost = calculate_cost(settings.gemini_model, input_tokens, output_tokens)

    async with SessionLocal() as session:
        log = UsageLog(
            endpoint=endpoint,
            model=settings.gemini_model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost,
        )
        session.add(log)
        await session.commit()

    return response.text or ""