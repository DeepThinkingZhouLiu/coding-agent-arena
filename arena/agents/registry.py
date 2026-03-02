from .claude_adapter import ClaudeAdapter
from .codex_adapter import CodexAdapter
from .opencode_adapter import OpenCodeAdapter

ADAPTERS = {
    "claude": ClaudeAdapter(),
    "codex": CodexAdapter(),
    "opencode": OpenCodeAdapter(),
}


def get_adapter(name: str):
    adapter = ADAPTERS.get(name)
    if not adapter:
        raise ValueError(f"Unknown agent: {name}. Available: {list(ADAPTERS.keys())}")
    return adapter


def get_all_status() -> dict[str, dict]:
    result = {}
    for name, adapter in ADAPTERS.items():
        available, msg = adapter.check_availability()
        result[name] = {"available": available, "message": msg}
    return result
