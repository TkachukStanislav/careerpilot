import json

from app.cache import redis_client

MAX_MESSAGES = 20
TTL_SECONDS = 60 * 60 * 24


async def get_history(chat_id: str) -> list[dict]:
    items = await redis_client.lrange(f"chat:{chat_id}", 0, -1)
    return [json.loads(item) for item in items]


async def add_message(chat_id: str, role: str, text: str) -> None:
    key = f"chat:{chat_id}"
    message = json.dumps({"role": role, "text": text}, ensure_ascii=False)
    await redis_client.rpush(key, message)
    await redis_client.ltrim(key, -MAX_MESSAGES, -1)
    await redis_client.expire(key, TTL_SECONDS)


async def clear_history(chat_id: str) -> None:
    key = f"chat:{chat_id}"
    await redis_client.delete(key) 