import asyncio
from typing import Callable, Awaitable
from arena.agents.registry import get_adapter
from arena.services.runner import run_agent
from arena.db import create_task, create_run, update_task
from arena.models import TaskCreate, RunStatus
from datetime import datetime


async def start_arena(task_data: TaskCreate, send_ws: Callable[[dict], Awaitable[None]]) -> str:
    """Fan-out: run same prompt on multiple agents concurrently. Returns task_id."""
    task = await create_task(task_data)
    task_id = task.id

    runs = {}
    for agent_name in task_data.agents:
        run = await create_run(
            task_id=task_id,
            agent=agent_name.value,
            stage=0,
            input_prompt=task_data.prompt,
        )
        runs[agent_name.value] = run

    await send_ws({"type": "arena_started", "task_id": task_id, "agents": list(runs.keys())})

    async def agent_task(agent_name: str, run):
        adapter = get_adapter(agent_name)
        model = (task_data.model_overrides or {}).get(agent_name)

        async def on_event(event):
            await send_ws({
                "type": "agent_event",
                "agent": agent_name,
                "run_id": run.id,
                "event_type": event.type,
                "content": event.content,
                "is_final": event.is_final,
            })

        return await run_agent(
            run_id=run.id,
            adapter=adapter,
            prompt=task_data.prompt,
            on_event=on_event,
            working_dir=task_data.working_dir,
            model=model,
        )

    results_list = await asyncio.gather(
        *(agent_task(name, run) for name, run in runs.items()),
        return_exceptions=True,
    )

    results = {}
    for name, res in zip(runs.keys(), results_list):
        if isinstance(res, Exception):
            results[name] = {"error": str(res)}
        else:
            results[name] = res

    await update_task(task_id, status=RunStatus.COMPLETED, completed_at=datetime.utcnow().isoformat())
    await send_ws({"type": "arena_complete", "task_id": task_id, "results": results})

    return task_id
