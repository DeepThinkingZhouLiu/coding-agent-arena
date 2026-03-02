from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import shutil


@dataclass
class AgentEvent:
    type: str  # "text", "tool_use", "status", "result", "error"
    content: str
    raw: dict | None = None
    is_final: bool = False


class AgentAdapter(ABC):
    name: str

    @abstractmethod
    def build_command(self, prompt: str, working_dir: str | None = None, model: str | None = None) -> list[str]:
        ...

    @abstractmethod
    async def parse_output(self, line: str) -> AgentEvent | None:
        ...

    @abstractmethod
    def extract_result(self, events: list[AgentEvent]) -> dict:
        ...

    def check_availability(self) -> tuple[bool, str]:
        if not shutil.which(self.name):
            return False, f"{self.name} CLI not found in PATH"
        return True, "ok"
