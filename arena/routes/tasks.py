from fastapi import APIRouter
from arena.db import list_tasks, get_task, get_runs_for_task
from arena.agents.registry import get_all_status

router = APIRouter(prefix="/api", tags=["tasks"])


@router.get("/tasks")
async def list_all_tasks(limit: int = 50, offset: int = 0):
    return await list_tasks(limit, offset)


@router.get("/tasks/{task_id}")
async def get_task_detail(task_id: str):
    task = await get_task(task_id)
    runs = await get_runs_for_task(task_id)
    return {"task": task, "runs": runs}


@router.get("/agents/status")
async def agents_status():
    return get_all_status()
