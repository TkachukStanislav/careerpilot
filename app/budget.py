from datetime import datetime, time, timezone

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import UsageLog


async def spent_today() -> float:
    today = datetime.now(timezone.utc).date()
    start = datetime.combine(today, time.min, tzinfo=timezone.utc)
    query = select(func.coalesce(func.sum(UsageLog.cost_usd), 0)).where(
        UsageLog.created_at >= start
    )
    async with SessionLocal() as session:
        return float(await session.scalar(query))