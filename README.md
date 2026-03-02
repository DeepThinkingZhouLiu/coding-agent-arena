# Coding Agent Arena

同一任务并行发给多个 Coding Agent 对比结果，或串行组成 Pipeline（Agent A 做 plan → Agent B 实现 → Agent C review）。

## Quick Start

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 设置环境变量（按需）
export OPENAI_API_KEY="sk-..."         # Codex 需要
export OPENCODE_API_KEY="sk-..."       # OpenCode 自定义 API 需要

# 3. 启动
python run.py

# 访问 http://localhost:8420
```

## Agent 配置指南

### Claude Code

**安装**：
```bash
npm install -g @anthropic-ai/claude-code
```

**认证**：首次运行 `claude` 会引导你登录 Anthropic 账户，登录一次后自动保存。

**无需额外配置**，Arena 会自动使用 `--dangerously-skip-permissions` 跳过权限审批。

### OpenAI Codex

**安装**：
```bash
npm install -g @openai/codex
```

**认证**：设置环境变量：
```bash
export OPENAI_API_KEY="sk-..."
```

Arena 使用 `--full-auto --skip-git-repo-check` 自动跳过权限审批和 git 检查。

### OpenCode

**安装**：
```bash
npm install -g opencode-ai@latest
```

**认证**：OpenCode 支持自定义 OpenAI 兼容 API。配置在项目根目录的 `opencode.json`：

```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "custom-gpt": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "My API",
      "options": {
        "baseURL": "http://your-api-server:3000/v1",
        "apiKey": "{env:OPENCODE_API_KEY}"
      },
      "models": {
        "gpt-4o": {
          "name": "GPT-4o",
          "limit": { "context": 128000, "output": 16384 }
        }
      }
    }
  },
  "model": "custom-gpt/gpt-4o"
}
```

然后设置：
```bash
export OPENCODE_API_KEY="sk-..."
```

如果你直接用 OpenAI 官方 API，也可以改成：
```json
{
  "provider": {
    "openai": {
      "options": { "apiKey": "{env:OPENAI_API_KEY}" }
    }
  },
  "model": "openai/gpt-4o"
}
```

## 环境变量汇总

| 变量 | 用途 | 必须? |
|------|------|-------|
| `OPENAI_API_KEY` | Codex CLI 认证 | 用 Codex 时必须 |
| `OPENCODE_API_KEY` | OpenCode 自定义 API 认证 | 用 OpenCode 时必须 |
| `ARENA_PORT` | 服务端口（默认 8420） | 否 |
| `ARENA_HOST` | 监听地址（默认 0.0.0.0） | 否 |

## 两种模式

### Arena Mode（并行对比）
同一 prompt 同时发给 2-3 个 agent，side-by-side 实时流式展示输出，完成后显示耗时/成本。

### Pipeline Mode（流水线）
定义多个 stage，前一个 stage 的输出自动传给下一个 stage。例如：
- Stage 1: Claude 做 plan
- Stage 2: Codex 实现代码
- Stage 3: OpenCode review

## 权限与安全说明

Arena 在调用 agent 时会自动跳过权限审批（否则子进程会卡住等待用户输入）：

| Agent | Flag | 效果 |
|-------|------|------|
| Claude Code | `--dangerously-skip-permissions` | 跳过所有工具执行确认 |
| Codex | `--full-auto --skip-git-repo-check` | 全自动模式 + 跳过 git 仓库检查 |
| OpenCode | 默认无交互 | `opencode run` 本身是非交互模式 |

**注意**：如果你给 agent 指定了 `working_dir`（工作目录），agent 会在该目录下执行文件读写操作。请确保指向的是你希望被修改的项目目录。

## 技术架构

```
Browser ←WebSocket→ FastAPI ←asyncio.subprocess→ claude CLI
                             ←asyncio.subprocess→ codex CLI
                             ←asyncio.subprocess→ opencode CLI
```

- Backend: Python FastAPI + uvicorn + aiosqlite (SQLite)
- Frontend: 纯 HTML/CSS/JS，无构建步骤
- Agent 调用: 通过子进程启动 CLI，逐行读 stdout，WebSocket 实时推送

## 添加新 Agent

在 `arena/agents/` 下创建新适配器，实现 `AgentAdapter` 接口：

```python
class MyAgentAdapter(AgentAdapter):
    name = "my-agent"

    def build_command(self, prompt, working_dir, model) -> list[str]:
        return ["my-agent", "run", prompt]

    async def parse_output(self, line: str) -> AgentEvent | None:
        return AgentEvent(type="text", content=line.strip(), raw=None)

    def extract_result(self, events) -> dict:
        return {"result_text": "\n".join(e.content for e in events if e.type == "text")}

    def check_availability(self) -> tuple[bool, str]:
        return (True, "ok") if shutil.which("my-agent") else (False, "not found")
```

然后在 `arena/agents/registry.py` 注册即可。
