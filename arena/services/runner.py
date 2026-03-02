import asyncio
import time
from typing import Callable, Awaitable
from arena.agents.base import AgentAdapter, AgentEvent
from arena.db import update_run, append_run_output
from arena.models import RunStatus
from arena.config import PROJECT_ROOT
from datetime import datetime


async def run_agent(
    run_id: str,
    adapter: AgentAdapter,
    prompt: str,
    on_event: Callable[[AgentEvent], Awaitable[None]],
    working_dir: str | None = None,
    model: str | None = None,
) -> dict:
    """Spawn agent CLI subprocess, stream output via on_event callback, return result metadata."""
    cmd = adapter.build_command(prompt, working_dir, model)
    events: list[AgentEvent] = []
    start_time = time.time()

    await update_run(run_id, status=RunStatus.RUNNING, started_at=datetime.utcnow().isoformat())

    # For opencode, cwd must be the project root where opencode.json lives
    # For others, use the user-specified working_dir or project root
    cwd = working_dir or str(PROJECT_ROOT)

    proc = None
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
        )

        async for raw_line in proc.stdout:
            line = raw_line.decode("utf-8", errors="replace")
            event = await adapter.parse_output(line)
            if event:
                events.append(event)
                await append_run_output(run_id, event.content + "\n")
                await on_event(event)

        await proc.wait()
        elapsed_ms = int((time.time() - start_time) * 1000)

        stderr_data = await proc.stderr.read()
        stderr_text = stderr_data.decode("utf-8", errors="replace").strip()

        if proc.returncode != 0 and not any(e.is_final for e in events):
            error_event = AgentEvent(type="error", content=stderr_text or f"Process exited with code {proc.returncode}", raw=None, is_final=True)
            events.append(error_event)
            await on_event(error_event)
            await update_run(run_id, status=RunStatus.FAILED, error=error_event.content, duration_ms=elapsed_ms, completed_at=datetime.utcnow().isoformat())
            return {"error": error_event.content, "duration_ms": elapsed_ms}

        result = adapter.extract_result(events)
        result["duration_ms"] = result.get("duration_ms") or elapsed_ms
        await update_run(
            run_id,
            status=RunStatus.COMPLETED,
            cost_usd=result.get("cost_usd"),
            duration_ms=result["duration_ms"],
            completed_at=datetime.utcnow().isoformat(),
        )
        return result

    except asyncio.CancelledError:
        if proc and proc.returncode is None:
            proc.kill()
            await proc.wait()
        await update_run(run_id, status=RunStatus.CANCELLED, completed_at=datetime.utcnow().isoformat())
        raise

    except Exception as exc:
        elapsed_ms = int((time.time() - start_time) * 1000)
        await update_run(run_id, status=RunStatus.FAILED, error=str(exc), duration_ms=elapsed_ms, completed_at=datetime.utcnow().isoformat())
        await on_event(AgentEvent(type="error", content=str(exc), raw=None, is_final=True))
        return {"error": str(exc), "duration_ms": elapsed_ms}
