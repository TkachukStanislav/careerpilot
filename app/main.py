from fastapi import FastAPI, Response
from sqlalchemy import text

from app.cache import redis_client
from app.db import SessionLocal

app = FastAPI(title="CareerPilot")


async def check_db() -> bool:
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def check_redis() -> bool:
    try:
        await redis_client.ping()
        return True
    except Exception:
        return False


@app.get("/health")
async def health(response: Response):
    db_ok = await check_db()
    redis_ok = await check_redis()
    if not (db_ok and redis_ok):
        response.status_code = 503
    return {
        "db": "ok" if db_ok else "error",
        "redis": "ok" if redis_ok else "error",
    }