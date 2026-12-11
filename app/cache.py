from redis.asyncio import Redis
import hashlib
from app.config import settings

redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
def ask_cache_key(question: str, document_id: int | None) -> str:
    raw = f"{document_id}:{question.strip().lower()}"
    return "ask:" + hashlib.sha256(raw.encode()).hexdigest()
async def hit_limit(client_id: str, limit: int = 10, window: int = 60) -> bool:
    key = f"limit:{client_id}"
    count = await redis_client.incr(key)
    if count == 1:
        await redis_client.expire(key, window)
    return count > limit    