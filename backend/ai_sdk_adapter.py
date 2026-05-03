"""
Adapter that bridges the Microsoft Agent Framework to the Vercel AI SDK
Data Stream Protocol (UI Message Stream, v1).

Maps agent-framework streaming `Content` chunks to AI SDK parts:
  - text            -> text-start / text-delta / text-end
  - function_call   -> tool-input-start / tool-input-delta / tool-input-available
  - function_result -> tool-output-available

Protocol reference:
https://ai-sdk.dev/docs/ai-sdk-ui/stream-protocol#data-stream-protocol
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Any, AsyncIterator, Iterable


# --------------------------- UI Message helpers --------------------------- #

@dataclass
class IChatTurn:
    role: str  # "user" | "assistant" | "system"
    text: str


def ui_messages_to_turns(ui_messages: Iterable[dict[str, Any]]) -> list[IChatTurn]:
    """Flatten Vercel AI SDK UIMessages (with `parts`) into role+text turns."""
    turns: list[IChatTurn] = []
    for msg in ui_messages:
        role = msg.get("role", "user")
        parts = msg.get("parts") or []
        text_chunks: list[str] = []
        for part in parts:
            if part.get("type") == "text" and part.get("text"):
                text_chunks.append(part["text"])
        if not text_chunks and isinstance(msg.get("content"), str):
            text_chunks.append(msg["content"])
        if text_chunks:
            turns.append(IChatTurn(role=role, text="\n".join(text_chunks)))
    return turns


# --------------------- AI SDK Data Stream encoding ----------------------- #

def _sse(payload: dict[str, Any] | str) -> bytes:
    if isinstance(payload, str):
        return f"data: {payload}\n\n".encode("utf-8")
    return f"data: {json.dumps(payload, separators=(',', ':'))}\n\n".encode("utf-8")


def _content_to_dict(content: Any) -> dict[str, Any]:
    if hasattr(content, "to_dict"):
        return content.to_dict()
    return dict(vars(content))


async def stream_agent_to_ui_messages(
    agent: Any,
    turns: list[IChatTurn],
) -> AsyncIterator[bytes]:
    """Run the agent and yield AI SDK UI message stream chunks (SSE)."""
    message_id = f"msg_{uuid.uuid4().hex}"
    text_id = f"txt_{uuid.uuid4().hex}"

    prompt = _turns_to_prompt(turns)

    yield _sse({"type": "start", "messageId": message_id})
    yield _sse({"type": "start-step"})

    text_started = False
    # call_id -> {name, buffer, started, finalized}
    tool_state: dict[str, dict[str, Any]] = {}

    try:
        async for chunk in agent.run(prompt, stream=True):
            for content in (getattr(chunk, "contents", None) or []):
                data = _content_to_dict(content)
                ctype = data.get("type")

                if ctype == "text":
                    delta = data.get("text") or ""
                    if not delta:
                        continue
                    if not text_started:
                        yield _sse({"type": "text-start", "id": text_id})
                        text_started = True
                    yield _sse({
                        "type": "text-delta",
                        "id": text_id,
                        "delta": delta,
                    })

                elif ctype == "function_call":
                    call_id = data.get("call_id") or ""
                    name = data.get("name") or ""
                    args_chunk = data.get("arguments") or ""
                    state = tool_state.setdefault(
                        call_id,
                        {"name": name, "buffer": "", "started": False, "finalized": False},
                    )
                    if name and not state["name"]:
                        state["name"] = name
                    if not state["started"]:
                        yield _sse({
                            "type": "tool-input-start",
                            "toolCallId": call_id,
                            "toolName": state["name"],
                        })
                        state["started"] = True
                    if args_chunk:
                        state["buffer"] += args_chunk
                        yield _sse({
                            "type": "tool-input-delta",
                            "toolCallId": call_id,
                            "inputTextDelta": args_chunk,
                        })

                elif ctype == "function_result":
                    call_id = data.get("call_id") or ""
                    state = tool_state.get(call_id)
                    if state and not state["finalized"]:
                        try:
                            parsed_input = json.loads(state["buffer"]) if state["buffer"] else {}
                        except json.JSONDecodeError:
                            parsed_input = {"_raw": state["buffer"]}
                        yield _sse({
                            "type": "tool-input-available",
                            "toolCallId": call_id,
                            "toolName": state["name"],
                            "input": parsed_input,
                        })
                        state["finalized"] = True
                    yield _sse({
                        "type": "tool-output-available",
                        "toolCallId": call_id,
                        "output": data.get("result"),
                    })

    except Exception as exc:
        yield _sse({"type": "error", "errorText": str(exc)})
        yield _sse("[DONE]")
        return

    if text_started:
        yield _sse({"type": "text-end", "id": text_id})
    yield _sse({"type": "finish-step"})
    yield _sse({"type": "finish"})
    yield _sse("[DONE]")


def _turns_to_prompt(turns: list[IChatTurn]) -> str:
    lines: list[str] = []
    for turn in turns:
        tag = {"user": "User", "assistant": "Assistant", "system": "System"}.get(
            turn.role, turn.role.capitalize()
        )
        lines.append(f"{tag}: {turn.text}")
    lines.append("Assistant:")
    return "\n".join(lines)
