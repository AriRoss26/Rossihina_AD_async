import asyncio
import time
import httpx
from app.storage import update_task
from app.logger import get_logger

logger = get_logger(__name__)
task_queue: asyncio.Queue = asyncio.Queue()

async def send_callback(callback_url: str, payload: dict, retries: int = 3):
    for attempt in range(1, retries + 1):
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(callback_url, json=payload)
                response.raise_for_status()
                logger.info(f"Callback delivered to {callback_url} (attempt {attempt})")
                return
        except Exception as e:
            logger.error(
                f"Callback error (attempt {attempt}/{retries}) to {callback_url}: {e}"
            )
            if attempt < retries:
                await asyncio.sleep(2)

async def long_running_task(task_id: str, input_data: dict):
    callback_url = input_data.get("callback_url")
    logger.info(f"Started processing task {task_id}")
    try:
        total_steps = 10
        for step in range(1, total_steps + 1):
            await asyncio.sleep(1)
            await update_task(
                task_id,
                "running",
                {"progress": step, "total": total_steps},
            )
        result = {"output": f"Processed {input_data.get('name', 'unknown')}"}
        await update_task(task_id, "completed", result)
        logger.info(f"Task {task_id} completed successfully")
        if callback_url:
            await send_callback(
                callback_url,
                {"task_id": task_id, "status": "completed", "result": result},
            )
    except Exception as e:
        error_result = {"error": str(e)}
        await update_task(task_id, "error", error_result)
        logger.error(f"Task {task_id} failed with error: {e}")
        if callback_url:
            await send_callback(
                callback_url,
                {"task_id": task_id, "status": "error", "result": error_result},
            )

async def task_worker():
    logger.info("Task worker started")
    while True:
        task_id, input_data = await task_queue.get()
        try:
            await long_running_task(task_id, input_data)
        finally:
            task_queue.task_done()

def sync_cpu_bound(data: dict) -> dict:
    logger.info(f"Running sync_cpu_bound with data={data}")
    time.sleep(3)
    return {"computed": data.get("value", 0) * 2}