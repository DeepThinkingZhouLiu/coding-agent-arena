from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from arena.models import TaskCreate
from arena.services.pipeline_service import start_pipeline
import json

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


@router.websocket("/ws")
async def pipeline_websocket(ws: WebSocket):
    await ws.accept()
    try:
        raw = await ws.receive_text()
        task_data = TaskCreate(**json.loads(raw))
        task_data.mode = "pipeline"

        async def send_ws(msg: dict):
            await ws.send_json(msg)

        await start_pipeline(task_data, send_ws)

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
