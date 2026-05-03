"""
FastAPI backend that exposes a single POST /api/chat endpoint compatible with
Vercel AI SDK `useChat`. Powered by Microsoft Agent Framework + Azure OpenAI.
"""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient

from ai_sdk_adapter import stream_agent_to_ui_messages, ui_messages_to_turns
from tools import SAMPLE_TOOLS

load_dotenv()

API_KEY = os.environ["AZURE_API_KEY"]
BASE_URL = os.environ["OPENAI_BASE_URL"]
MODEL = os.environ.get("MODEL", "gpt-5.5")

# Build the agent once at startup. The OpenAIChatClient with an explicit
# `base_url` targets the Azure OpenAI v1 OpenAI-compatible surface.
client = OpenAIChatClient(api_key=API_KEY, base_url=BASE_URL, model=MODEL)
agent = Agent(
    client=client,
    name="HelloAgent",
    instructions=(
        "You are a helpful, friendly assistant. Keep answers concise. "
        "Use the available tools (get_weather, get_current_time, calculate) "
        "whenever they help answer the user's question."
    ),
    tools=SAMPLE_TOOLS,
)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/chat")
async def chat(request: Request) -> StreamingResponse:
    body: dict[str, Any] = await request.json()
    ui_messages = body.get("messages", [])
    turns = ui_messages_to_turns(ui_messages)

    return StreamingResponse(
        stream_agent_to_ui_messages(agent=agent, turns=turns),
        media_type="text/event-stream",
        headers={
            # Required by the AI SDK to recognize a custom UI message stream.
            "x-vercel-ai-ui-message-stream": "v1",
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
        },
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "model": MODEL}
