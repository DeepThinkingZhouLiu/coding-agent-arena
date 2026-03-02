import json
from .base import AgentAdapter, AgentEvent


class ClaudeAdapter(AgentAdapter):
    name = "claude"

    # Tools to auto-approve so Claude doesn't block on permission prompts
    ALLOWED_TOOLS = "Bash,Read,Write,Edit,Glob,Grep,WebFetch,WebSearch"

    def build_command(self, prompt: str, working_dir: str | None = None, model: str | None = None) -> list[str]:
        cmd = [
            "claude", "-p", prompt,
            "--output-format", "stream-json",
            "--verbose",
            "--permission-mode", "dontAsk",
            "--allowedTools", self.ALLOWED_TOOLS,
        ]
        if model:
            cmd.extend(["--model", model])
        return cmd

    async def parse_output(self, line: str) -> AgentEvent | None:
        line = line.strip()
        if not line:
            return None
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            return AgentEvent(type="text", content=line, raw=None)

        msg_type = data.get("type", "")

        if msg_type == "assistant":
            message = data.get("message", {})
            content_blocks = message.get("content", [])
            texts = []
            for block in content_blocks:
                if block.get("type") == "text":
                    texts.append(block.get("text", ""))
                elif block.get("type") == "tool_use":
                    texts.append(f"\n[Tool: {block.get('name', '?')}]\n")
            text = "".join(texts)
            if text:
                return AgentEvent(type="text", content=text, raw=data)
            return None

        elif msg_type == "result":
            result_text = data.get("result", "")
            return AgentEvent(type="result", content=result_text, raw=data, is_final=True)

        elif msg_type == "system":
            subtype = data.get("subtype", "")
            return AgentEvent(type="status", content=f"[{subtype}]", raw=data)

        return None

    def extract_result(self, events: list[AgentEvent]) -> dict:
        for e in reversed(events):
            if e.type == "result" and e.raw:
                return {
                    "cost_usd": e.raw.get("total_cost_usd"),
                    "duration_ms": e.raw.get("duration_ms"),
                    "result_text": e.raw.get("result", ""),
                    "num_turns": e.raw.get("num_turns"),
                }
        full_text = "\n".join(e.content for e in events if e.type == "text")
        return {"result_text": full_text}
