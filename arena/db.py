import json
import aiosqlite
from datetime import datetime
from arena.config import DB_PATH
from arena.models import Task, AgentRun, TaskCreate, RunStatus, AgentType

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    prompt TEXT NOT NULL,
    mode TEXT NOT NULL,
    agents TEXT NOT NULL,
    working_dir TEXT,
    model_overrides TEXT,
    pipeline_stages TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS agent_runs (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL REFERENCES tasks(id),
    agent TEXT NOT NULL,
    stage INTEGER NOT NULL DEFAULT 0,
    stage_role TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    input_prompt TEXT NOT NULL,
    output TEXT NOT NULL DEFAULT '',
    duration_ms INTEGER,
    cost_usd REAL,
    error TEXT,
    started_at TEXT,
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_runs_task ON agent_runs(task_id);
"""


def get_db():
    return aiosqlite.connect(DB_PATH)


async def init_db():
    async with get_db() as db:
        await db.executescript(SCHEMA)
        await db.commit()


async def create_task(data: TaskCreate) -> Task:
    task = Task(
        prompt=data.prompt,
        mode=data.mode,
        agents=data.agents,
        working_dir=data.working_dir,
        model_overrides=data.model_overrides,
        pipeline_stages=data.pipeline_stages,
    )
    async with get_db() as db:
        await db.execute(
            "INSERT INTO tasks (id, prompt, mode, agents, working_dir, model_overrides, pipeline_stages, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                task.id,
                task.prompt,
                task.mode.value,
                json.dumps([a.value for a in task.agents]),
                task.working_dir,
                json.dumps(task.model_overrides) if task.model_overrides else None,
                json.dumps(task.pipeline_stages) if task.pipeline_stages else None,
                task.status.value,
                task.created_at,
            ),
        )
        await db.commit()
    return task


async def update_task(task_id: str, **kwargs):
    sets = []
    vals = []
    for k, v in kwargs.items():
        if isinstance(v, RunStatus):
            v = v.value
        sets.append(f"{k} = ?")
        vals.append(v)
    vals.append(task_id)
    async with get_db() as db:
        await db.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id = ?", vals)
        await db.commit()


async def get_task(task_id: str) -> dict | None:
    async with get_db() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)) as cur:
            row = await cur.fetchone()
            if row:
                d = dict(row)
                d["agents"] = json.loads(d["agents"])
                if d["model_overrides"]:
                    d["model_overrides"] = json.loads(d["model_overrides"])
                if d["pipeline_stages"]:
                    d["pipeline_stages"] = json.loads(d["pipeline_stages"])
                return d
    return None


async def list_tasks(limit: int = 50, offset: int = 0) -> list[dict]:
    async with get_db() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ) as cur:
            rows = await cur.fetchall()
            results = []
            for row in rows:
                d = dict(row)
                d["agents"] = json.loads(d["agents"])
                if d["model_overrides"]:
                    d["model_overrides"] = json.loads(d["model_overrides"])
                if d["pipeline_stages"]:
                    d["pipeline_stages"] = json.loads(d["pipeline_stages"])
                results.append(d)
            return results


async def create_run(task_id: str, agent: str, stage: int = 0, input_prompt: str = "", stage_role: str | None = None) -> AgentRun:
    run = AgentRun(
        task_id=task_id,
        agent=AgentType(agent),
        stage=stage,
        stage_role=stage_role,
        input_prompt=input_prompt,
    )
    async with get_db() as db:
        await db.execute(
            "INSERT INTO agent_runs (id, task_id, agent, stage, stage_role, status, input_prompt, output) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (run.id, run.task_id, run.agent.value, run.stage, run.stage_role, run.status.value, run.input_prompt, run.output),
        )
        await db.commit()
    return run


async def update_run(run_id: str, **kwargs):
    sets = []
    vals = []
    for k, v in kwargs.items():
        if isinstance(v, RunStatus):
            v = v.value
        sets.append(f"{k} = ?")
        vals.append(v)
    vals.append(run_id)
    async with get_db() as db:
        await db.execute(f"UPDATE agent_runs SET {', '.join(sets)} WHERE id = ?", vals)
        await db.commit()


async def append_run_output(run_id: str, text: str):
    async with get_db() as db:
        await db.execute("UPDATE agent_runs SET output = output || ? WHERE id = ?", (text, run_id))
        await db.commit()


async def get_runs_for_task(task_id: str) -> list[dict]:
    async with get_db() as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM agent_runs WHERE task_id = ? ORDER BY stage, agent", (task_id,)
        ) as cur:
            return [dict(row) for row in await cur.fetchall()]
