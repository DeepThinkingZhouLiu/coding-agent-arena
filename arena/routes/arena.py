from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from arena.models import TaskCreate
from arena.services.arena_service import start_arena
import json

router = APIRouter(prefix="/api/arena", tags=["arena"])


@router.websocket("/ws")
async def arena_websocket(ws: WebSocket):
    await ws.accept()
    try:
        raw = await ws.receive_text()
        task_data = TaskCreate(**json.loads(raw))
        task_data.mode = "arena"

        async def send_ws(msg: dict):
            await ws.send_json(msg)

        await start_arena(task_data, send_ws)

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await ws.send_json({"type": "error", "content": str(e)})
        except Exception:
            pass
    finally:
        try:
            await ws.close()
        except Exception:
            pass
