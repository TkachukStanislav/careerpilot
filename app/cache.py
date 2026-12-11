from redis.asyncio import Redis
import hashlib
from app.config import settings

redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
def ask_cache_key(question: str, document_id: int | None) -> str:
    raw = f"{document_id}:{question.strip().lower()}"
    return "ask:" + hashlib.sha256(raw.encode()).hexdigest()