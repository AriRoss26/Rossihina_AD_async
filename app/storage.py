import json
from typing import Any, Optional
from uuid import uuid4
import redis.asyncio as aioredis

from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)

redis_client = aioredis.from_url(settings.redis_url, decode_responses=True)

def _task_key(task_id: str) -> str:
    return f"task:{task_id}"

async def create_task() -> str:
    task_id = str(uuid4())
    data = {"status": "pending", "result": None}
    await redis_client.set(
        _task_key(task_id),
        json.dumps(data),
        ex=settings.task_ttl_seconds,
    )
    logger.info(f"Task {task_id} created in Redis (TTL={settings.task_ttl_seconds}s)")
    return task_id

async def update_task(task_id: str, status: str, result: Any = None):
    key = _task_key(task_id)
    raw = await redis_client.get(key)
    if raw is not None:
        data = json.loads(raw)
        data["status"] = status
        if result is not None:
            data["result"] = result
        await redis_client.set(
            key,
            json.dumps(data),
            ex=settings.task_ttl_seconds,
        )
        logger.info(f"Task {task_id} updated: status={status}")

async def get_task(task_id: str) -> Optional[dict]:
    raw = await redis_client.get(_task_key(task_id))
    if raw is None:
        return None
    return json.loads(raw)