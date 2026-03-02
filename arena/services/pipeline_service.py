from typing import Callable, Awaitable
from arena.agents.registry import get_adapter
from arena.services.runner import run_agent
from arena.db import create_task, create_run, update_task
from arena.models import TaskCreate, RunStatus
from datetime import datetime


async def start_pipeline(task_data: TaskCreate, send_ws: Callable[[dict], Awaitable[None]]) -> str:
    """Sequential pipeline: each stage's output feeds into next stage's prompt. Returns task_id."""
    task = await create_task(task_data)
    task_id = task.id
    stages = task_data.pipeline_stages or []

    if not stages:
        await send_ws({"type": "error", "content": "No pipeline stages defined"})
        return task_id

    await send_ws({"type": "pipeline_started", "task_id": task_id, "stages": stages})

    previous_output = task_data.prompt

    for stage_idx, stage in enumerate(stages):
        agent_name = stage["agent"]
        role = stage.get("role", f"stage_{stage_idx}")
        template = stage.get("prompt_template", "{input}")

        stage_prompt = template.replace("{input}", previous_output)

        run = await create_run(
            task_id=task_id,
            agent=agent_name,
            stage=stage_idx,
            stage_role=role,
            input_prompt=stage_prompt,
        )

        await send_ws({
            "type": "pipeline_stage_start",
            "task_id": task_id,
            "stage": stage_idx,
            "role": role,
            "agent": agent_name,
        })

        adapter = get_adapter(agent_name)
        model = (task_data.model_overrides or {}).get(agent_name)
        accumulated = []

        async def on_event(event):
            accumulated.append(event.content)
            await send_ws({
                "type": "agent_event",
                "agent": agent_name,
                "run_id": run.id,
                "stage": stage_idx,
                "role": role,
                "event_type": event.type,
                "content": event.content,
                "is_final": event.is_final,
            })

        result = await run_agent(
            run_id=run.id,
            adapter=adapter,
            prompt=stage_prompt,
            on_event=on_event,
            working_dir=task_data.working_dir,
            model=model,
        )

        previous_output = result.get("result_text", "\n".join(accumulated))

        await send_ws({
            "type": "pipeline_stage_complete",
            "task_id": task_id,
            "stage": stage_idx,
            "role": role,
            "agent": agent_name,
            "result": result,
        })

        if result.get("error"):
            await update_task(task_id, status=RunStatus.FAILED, completed_at=datetime.utcnow().isoformat())
            await send_ws({"type": "pipeline_failed", "task_id": task_id, "failed_stage": stage_idx, "error": result["error"]})
            return task_id

    await update_task(task_id, status=RunStatus.COMPLETED, completed_at=datetime.utcnow().isoformat())
    await send_ws({"type": "pipeline_complete", "task_id": task_id})

    return task_id
