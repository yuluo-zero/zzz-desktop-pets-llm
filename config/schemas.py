"""Pydantic schemas and strict JSON validator for Dracaene & Fairy desktop pet LLMs."""
from __future__ import annotations

import json
import re
from typing import Type, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

T = TypeVar("T", bound=BaseModel)
THINK_TAG_RE = re.compile(r"</?think>", re.IGNORECASE)

FAIRY_TOOL_INTENTS = (
    "none",
    "set_reminder",
    "create_todo",
    "check_schedule",
    "system_status",
    "power_monitor",
    "file_search",
    "app_launch",
    "focus_timer",
    "code_debug",
    "weather_brief",
    "sleep_guard",
    "note_capture",
)


def _reject_think(value: str, field_name: str) -> str:
    if THINK_TAG_RE.search(value):
        raise ValueError(f"{field_name} contains forbidden <think> tag")
    return value.strip()


class DracaeneReply(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    mood: str = Field(min_length=1, max_length=32)
    action: str = Field(min_length=1, max_length=120)
    reply: str = Field(min_length=1, max_length=600)

    @field_validator("mood", "action", "reply")
    @classmethod
    def no_think(cls, v: str, info) -> str:
        v = _reject_think(v, info.field_name)
        if not v:
            raise ValueError(f"{info.field_name} must not be empty")
        return v


class FairyReply(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    tone: str = Field(min_length=1, max_length=32)
    tool_intent: str = Field(min_length=1, max_length=64)
    reply: str = Field(min_length=1, max_length=600)

    @field_validator("tone", "tool_intent", "reply")
    @classmethod
    def no_think(cls, v: str, info) -> str:
        v = _reject_think(v, info.field_name)
        if not v:
            raise ValueError(f"{info.field_name} must not be empty")
        return v


SCHEMA_MAP: dict[str, Type[BaseModel]] = {
    "my-dracaene": DracaeneReply,
    "my-fairy": FairyReply,
}


def validate_pure_json(text: str, schema_cls: Type[T]) -> tuple[bool, T | None, str]:
    """Validate that output is a single raw JSON object with no <think> or markdown fences."""
    if not isinstance(text, str):
        return False, None, "Output is not a string"
    stripped = text.strip()
    if not stripped:
        return False, None, "Empty output"
    if THINK_TAG_RE.search(stripped):
        return False, None, "Contains <think> tag leakage"
    if stripped.startswith("```") or stripped.endswith("```"):
        return False, None, "Contains outer markdown code fence (```)"
    if not (stripped.startswith("{") and stripped.endswith("}")):
        return False, None, "Output does not start with '{' and end with '}'"
    try:
        obj = json.loads(stripped)
    except json.JSONDecodeError as e:
        return False, None, f"Invalid JSON: {e}"
    if not isinstance(obj, dict):
        return False, None, "Parsed JSON is not a single object"
    try:
        model = schema_cls.model_validate(obj)
    except Exception as e:
        return False, None, f"Schema validation failed: {e}"
    return True, model, "ok"
