"""Portable LM Studio OpenAI-compatible API client helper."""
from __future__ import annotations

import sys
from typing import Any

import requests


def resolve_lm_studio_model(api_base: str, preferred: str, model_id: str) -> str:
    """Auto-detect the active model ID exposed by LM Studio GET /v1/models."""
    url = api_base.rstrip("/") + "/models"
    try:
        resp = requests.get(url, timeout=3)
        resp.raise_for_status()
        ids = [str(it.get("id", "")).strip() for it in resp.json().get("data", []) if it.get("id")]
    except Exception:
        return preferred

    if not ids or preferred in ids:
        return preferred

    target = model_id.lower()
    short_target = target.removeprefix("my-")
    for mid in ids:
        if target in mid.lower():
            if mid != preferred:
                print(f"[LM-AUTO] Matched loaded model '{mid}' for preset '{model_id}'", file=sys.stderr)
            return mid
    for mid in ids:
        if short_target and short_target in mid.lower():
            print(f"[LM-AUTO] Matched loaded model '{mid}' for preset '{model_id}'", file=sys.stderr)
            return mid
    if len(ids) == 1:
        print(f"[LM-AUTO] Using sole loaded model '{ids[0]}'", file=sys.stderr)
        return ids[0]
    return preferred


def chat_lm_studio(
    api_base: str,
    model: str,
    messages: list[dict[str, str]],
    params: dict[str, Any],
    enable_thinking: bool = False,
    json_schema: dict[str, Any] | None = None,
    schema_name: str = "OutputSchema",
    timeout: int = 120,
) -> str:
    """Send a chat completion request to LM Studio Local Server."""
    url = api_base.rstrip("/") + "/chat/completions"
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": params.get("temperature", 0.75),
        "top_p": params.get("top_p", 0.92),
        "repeat_penalty": params.get("repeat_penalty", 1.12),
        "max_tokens": params.get("max_tokens", 512),
        "chat_template_kwargs": {"enable_thinking": bool(enable_thinking)},
    }
    if json_schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": json_schema},
        }
    resp = requests.post(url, json=payload, timeout=timeout)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]
