"""Sample tools for the chatbot agent."""

from __future__ import annotations

import datetime as _dt
from random import randint
from typing import Annotated

from agent_framework import tool
from pydantic import Field


@tool(approval_mode="never_require")
def get_weather(
    location: Annotated[str, Field(description="The city to get weather for.")],
) -> str:
    """Get the current weather for a given city."""
    conditions = ["sunny", "cloudy", "rainy", "stormy", "snowy"]
    return (
        f"The weather in {location} is {conditions[randint(0, 4)]} "
        f"with a high of {randint(-5, 35)}°C."
    )


@tool(approval_mode="never_require")
def get_current_time(
    timezone: Annotated[
        str,
        Field(description="IANA timezone name, e.g. 'UTC', 'Europe/London'."),
    ] = "UTC",
) -> str:
    """Return the current date and time in the requested timezone."""
    try:
        from zoneinfo import ZoneInfo

        now = _dt.datetime.now(ZoneInfo(timezone))
    except Exception:
        now = _dt.datetime.now(_dt.timezone.utc)
        timezone = "UTC"
    return f"It is {now.strftime('%Y-%m-%d %H:%M:%S')} ({timezone})."


@tool(approval_mode="never_require")
def calculate(
    expression: Annotated[
        str,
        Field(description="Arithmetic expression. Digits and + - * / ( ) . only."),
    ],
) -> str:
    """Evaluate a basic arithmetic expression."""
    allowed = set("0123456789.+-*/() ")
    if not expression or any(c not in allowed for c in expression):
        return "Error: only digits and + - * / ( ) . are allowed."
    try:
        # Safe: input is restricted to the allowed character set above.
        result = eval(expression, {"__builtins__": {}}, {})  # noqa: S307
    except Exception as exc:
        return f"Error evaluating expression: {exc}"
    return f"{expression} = {result}"


SAMPLE_TOOLS = [get_weather, get_current_time, calculate]
