# MAF × Vercel AI SDK Example

A basic streaming chatbot showing that the **Vercel AI SDK** `useChat` hook can
be powered by a **Python** backend built on the **Microsoft Agent Framework**
(MAF) with **Azure OpenAI** — through a small adapter that emits the AI SDK
**Data Stream Protocol**.

```
React (Vite) ──useChat──▶ FastAPI /api/chat ──▶ MAF Agent ──▶ Azure OpenAI
        ▲                                                         │
        └──── AI SDK data stream (SSE: text + tool parts) ◀────────
```

## Why this exists

The Vercel AI SDK's `useChat` is the easiest way to build a streaming chat UI,
but its examples ship with a TypeScript backend (`streamText`).
Many teams already run their agents in Python on Microsoft Agent Framework.
This repo shows the small adapter you need so the two stacks talk natively, with
zero changes on the React side — including streaming **tool calls** as proper
AI SDK tool parts.

## Repo layout

```
backend/                  # FastAPI + uv + Microsoft Agent Framework
  main.py                 # /api/chat endpoint, builds the Agent
  ai_sdk_adapter.py       # The adapter — MAF stream → AI SDK data stream
  tools.py                # Sample tools (weather, time, calculator)
  pyproject.toml          # uv-managed dependencies
  .env.example            # Template for Azure OpenAI credentials

frontend/                 # Vite + React + TypeScript
  src/App.tsx             # useChat() — vanilla AI SDK client
```

## Prerequisites

- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/) for Python deps
- Node.js 20+
- An Azure OpenAI deployment exposing the OpenAI-compatible v1 surface
  (`.../openai/v1/`)

## 1) Backend setup

```bash
cd backend
cp .env.example .env       # then fill in your real credentials
uv sync                    # install Python deps into .venv/
uv run uvicorn main:app --port 8000 --reload
```

`backend/.env`:

```env
AZURE_API_KEY=...
OPENAI_BASE_URL=https://your-resource.cognitiveservices.azure.com/openai/v1/
MODEL=gpt-5.5
```

The backend exposes `POST /api/chat` and `GET /health`.

## 2) Frontend setup

```bash
cd frontend
npm install
npm run dev                # http://localhost:5173
```

Open the dev URL and chat. Try prompts that exercise the sample tools:

- `What's the weather in Tokyo?` → `get_weather`
- `What time is it in Europe/London?` → `get_current_time`
- `What is 25 * 4?` → `calculate`
- `What's the weather in Paris and what is 12*7?` → both tools in parallel

The UI shows each tool call as a card with its input and output, then renders
the streamed assistant text underneath.

## How the adapter works

`backend/ai_sdk_adapter.py` translates Microsoft Agent Framework streaming
content into AI SDK
[Data Stream Protocol](https://ai-sdk.dev/docs/ai-sdk-ui/stream-protocol#data-stream-protocol)
events over Server-Sent Events:

| MAF content        | AI SDK part                                                   |
| ------------------ | ------------------------------------------------------------- |
| `text`             | `text-start` → `text-delta` → `text-end`                      |
| `function_call`    | `tool-input-start` → `tool-input-delta` → `tool-input-available` |
| `function_result`  | `tool-output-available`                                       |

The adapter also sets the required header so `useChat` recognizes a custom
stream:

```
x-vercel-ai-ui-message-stream: v1
```

That's the whole bridge. The React side is plain
`useChat({ transport: new DefaultChatTransport({ api: '/api/chat' }) })` — no
custom client code.

## Adding your own tools

Add a function with `@tool` and the Pydantic-typed parameters in
`backend/tools.py`, then include it in `SAMPLE_TOOLS`. Tool calls and results
will automatically stream into the UI as AI SDK tool parts.

```python
@tool(approval_mode="never_require")
def my_tool(
    query: Annotated[str, Field(description="What to look up.")],
) -> str:
    """Describe what the tool does — the model uses this."""
    return f"Result for {query}"
```

## Security notes

- **Secrets stay server-side.** The Azure API key only lives in `backend/.env`,
  which is git-ignored. The browser never sees it; the React app only talks to
  your FastAPI server.
- **Never commit `.env`.** Use `.env.example` as a template and share secrets
  via your team's secret manager.
- **CORS is locked to local dev origins** (`http://localhost:5173`,
  `http://localhost:3000`). Update the allowlist in `backend/main.py` for
  production.
- **`calculate` tool** validates input against an allow-list of characters
  before evaluating, so it cannot execute arbitrary Python.
- **Tool approval.** The samples use `approval_mode="never_require"` for
  brevity. For production, switch to `always_require` and wire up a
  human-in-the-loop confirmation step.
- **Rate limiting / auth.** This sample has none. Add your own (e.g. an auth
  middleware in FastAPI) before exposing the endpoint publicly.

## License

MIT
