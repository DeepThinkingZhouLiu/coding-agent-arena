from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional
from datetime import datetime
import uuid


class TaskMode(str, Enum):
    ARENA = "arena"
    PIPELINE = "pipeline"


class AgentType(str, Enum):
    CLAUDE = "claude"
    CODEX = "codex"
    OPENCODE = "opencode"


class RunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskCreate(BaseModel):
    prompt: str
    mode: TaskMode
    agents: list[AgentType]
    working_dir: Optional[str] = None
    model_overrides: Optional[dict[str, str]] = None
    pipeline_stages: Optional[list[dict]] = None


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    prompt: str
    mode: TaskMode
    agents: list[AgentType]
    working_dir: Optional[str] = None
    model_overrides: Optional[dict[str, str]] = None
    pipeline_stages: Optional[list[dict]] = None
    status: RunStatus = RunStatus.PENDING
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None


class AgentRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    agent: AgentType
    stage: int = 0
    stage_role: Optional[str] = None
    status: RunStatus = RunStatus.PENDING
    input_prompt: str
    output: str = ""
    duration_ms: Optional[int] = None
    cost_usd: Optional[float] = None
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
