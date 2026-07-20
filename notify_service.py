import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
from notify_core import send_message_from_queue, add_to_queue

app = FastAPI()


class Notification(BaseModel):
    station_id: str
    status: str
    emoji_status: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Старт фоновой задачи
    task = asyncio.create_task(send_message_from_queue())
    yield
    # Завершение lifespan (опционально: task.cancel() если нужно)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

app.router.lifespan_context = lifespan


@app.post("/notify/")
async def notify(notification: Notification):
    await add_to_queue(notification.station_id, notification.status, notification.emoji_status)
    return {"status": "added to queue"}
