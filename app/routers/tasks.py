import asyncio
import time
from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.storage import create_task, get_task
from app.tasks import long_running_task, sync_cpu_bound, task_queue
from typing import Optional
from pydantic import BaseModel, AnyHttpUrl

class ProcessRequest(BaseModel):
    name: str = "unknown"
    callback_url: Optional[str] = None

router = APIRouter()

notify_router = APIRouter(prefix="/notify", tags=["notifications"])
tasks_subrouter = APIRouter(prefix="/tasks", tags=["long tasks"])

def send_email(email: str, message: str):
    time.sleep(2)
    print(f"Email sent to {email}: {message}")

@notify_router.post("/email")
async def notify_email(email: str, message: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(send_email, email, message)
    return {"status": "email will be sent in background"}

@tasks_subrouter.post("/process")
async def start_processing(input_data: ProcessRequest):
    task_id = create_task()
    await task_queue.put((task_id, input_data.model_dump()))
    return {"task_id": task_id, "queue_size": task_queue.qsize()}

@tasks_subrouter.get("/{task_id}")
async def get_task_status(task_id: str):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@tasks_subrouter.post("/compute")
async def compute_sync(data: dict):
    result = await asyncio.to_thread(sync_cpu_bound, data)
    return result

router.include_router(notify_router)
router.include_router(tasks_subrouter)