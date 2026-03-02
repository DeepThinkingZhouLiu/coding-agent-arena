import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
DB_PATH = os.environ.get("ARENA_DB_PATH", str(PROJECT_ROOT / "arena.db"))
HOST = os.environ.get("ARENA_HOST", "0.0.0.0")
PORT = int(os.environ.get("ARENA_PORT", "8420"))

CLAUDE_CLI = os.environ.get("CLAUDE_CLI", "claude")
CODEX_CLI = os.environ.get("CODEX_CLI", "codex")
OPENCODE_CLI = os.environ.get("OPENCODE_CLI", "opencode")

# OpenCode default model (provider/model format)
OPENCODE_DEFAULT_MODEL = os.environ.get("OPENCODE_DEFAULT_MODEL", "custom-gpt/gpt-4o")
