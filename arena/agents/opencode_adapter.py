import json
import os
import shutil
from .base import AgentAdapter, AgentEvent


class OpenCodeAdapter(AgentAdapter):
    name = "opencode"

    def build_command(self, prompt: str, working_dir: str | None = None, model: str | None = None) -> list[str]:
        cmd = ["opencode", "run", "--format", "json", prompt]
        if model:
            cmd.extend(["-m", model])
        return cmd

    async def parse_output(self, line: str) -> AgentEvent | None:
        line = line.strip()
        if not line:
            return None

        # Skip non-JSON lines (e.g. migration messages)
        if not line.startswith("{"):
            if line and not line.startswith("sqlite") and not line.startswith("Performing") and not line.startswith("Database"):
                return AgentEvent(type="status", content=line, raw=None)
            return None

        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            return AgentEvent(type="text", content=line, raw=None)

        msg_type = data.get("type", "")

        if msg_type == "text":
            part = data.get("part", {})
            text = part.get("text", "")
            if text:
                return AgentEvent(type="text", content=text, raw=data)

        elif msg_type == "tool_call":
            part = data.get("part", {})
            tool_name = part.get("toolName", "unknown")
            return AgentEvent(type="tool_use", content=f"[Tool: {tool_name}]", raw=data)

        elif msg_type == "tool_result":
            return AgentEvent(type="status", content="[tool result]", raw=data)

        elif msg_type == "step_start":
            return AgentEvent(type="status", content="[step start]", raw=data)

        elif msg_type == "step_finish":
            part = data.get("part", {})
            tokens = part.get("tokens", {})
            cost = part.get("cost", 0)
            return AgentEvent(
                type="result",
                content="[step finish]",
                raw={
                    "cost": cost,
                    "tokens": tokens,
                    "reason": part.get("reason", ""),
                },
                is_final=True,
            )

        return None

    def extract_result(self, events: list[AgentEvent]) -> dict:
        result_text = "\n".join(e.content for e in events if e.type == "text")
        total_cost = 0
        total_tokens = {}

        for e in events:
            if e.type == "result" and e.raw:
                total_cost += e.raw.get("cost", 0)
                tokens = e.raw.get("tokens", {})
                for k, v in tokens.items():
                    if isinstance(v, (int, float)):
                        total_tokens[k] = total_tokens.get(k, 0) + v

        return {
            "result_text": result_text,
            "cost_usd": total_cost if total_cost else None,
            "tokens": total_tokens or None,
        }

    def check_availability(self) -> tuple[bool, str]:
        if not shutil.which("opencode"):
            return False, "opencode CLI not found in PATH"
        if not os.environ.get("OPENCODE_API_KEY"):
            return False, "OPENCODE_API_KEY not set (needed for custom API)"
        return True, "ok"
