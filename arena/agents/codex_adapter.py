import os
import shutil
from .base import AgentAdapter, AgentEvent


class CodexAdapter(AgentAdapter):
    name = "codex"

    def build_command(self, prompt: str, working_dir: str | None = None, model: str | None = None) -> list[str]:
        cmd = [
            "codex", "exec", prompt,
            "--full-auto",
            "--skip-git-repo-check",
        ]
        if model:
            cmd.extend(["-m", model])
        if working_dir:
            cmd.extend(["-C", working_dir])
        return cmd

    async def parse_output(self, line: str) -> AgentEvent | None:
        line = line.strip()
        if not line:
            return None
        if line.startswith("---") or line.startswith("OpenAI") or line.startswith("Codex"):
            return AgentEvent(type="status", content=line, raw=None)
        return AgentEvent(type="text", content=line, raw=None)

    def extract_result(self, events: list[AgentEvent]) -> dict:
        full_text = "\n".join(e.content for e in events if e.type == "text")
        return {"result_text": full_text}

    def check_availability(self) -> tuple[bool, str]:
        if not shutil.which("codex"):
            return False, "codex CLI not found in PATH"
        if not os.environ.get("OPENAI_API_KEY"):
            return False, "OPENAI_API_KEY not set"
        return True, "ok"
