import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.storage import get_task
from app.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(tags=["websocket"])

@router.websocket("/ws/task/{task_id}")
async def websocket_task_status(websocket: WebSocket, task_id: str):
    await websocket.accept()
    logger.info(f"WebSocket connected for task {task_id}")
    try:
        while True:
            task = await get_task(task_id)
            if not task:
                logger.warning(f"WebSocket: task {task_id} not found")
                await websocket.send_json({"error": "Task not found"})
                break
            await websocket.send_json(task)
            if task["status"] in ("completed", "error"):
                logger.info(
                    f"WebSocket closing for task {task_id} (status={task['status']})"
                )
                break
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        logger.info(f"Client disconnected for task {task_id}")
    except Exception as e:
        logger.error(f"WebSocket error for task {task_id}: {e}")