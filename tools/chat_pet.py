"""Interactive CLI & single-shot JSON client for Dracaene / Fairy via LM Studio."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config.schemas import SCHEMA_MAP, validate_pure_json  # noqa: E402
from tools.lm_client import chat_lm_studio, resolve_lm_studio_model  # noqa: E402

PRESETS_PATH = ROOT_DIR / "models" / "lm_studio_presets.json"


def load_preset(model_id: str) -> dict:
    data = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
    for m in data.get("models", []):
        if m.get("model_id") == model_id:
            return m
    raise RuntimeError(f"Preset '{model_id}' not found in {PRESETS_PATH}")


def format_reply(model_id: str, raw: str, as_json: bool) -> str:
    if as_json:
        return raw.strip()
    schema_cls = SCHEMA_MAP[model_id]
    ok, parsed, err = validate_pure_json(raw, schema_cls)
    if not ok or parsed is None:
        return f"[JSON_WARN: {err}] {raw.strip()}"
    if model_id == "my-dracaene":
        return f"[{parsed.mood}] ({parsed.action})\n德蕾琪娜：{parsed.reply}"
    return f"[{parsed.tone} | tool={parsed.tool_intent}]\nFairy：{parsed.reply}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Chat with Dracaene or Fairy via LM Studio API.")
    parser.add_argument("--pet", choices=("dracaene", "fairy"), required=True, help="Target desktop pet model.")
    parser.add_argument("--prompt", help="Single message to send (omit for interactive multi-turn chat).")
    parser.add_argument("--api-base", default="http://127.0.0.1:1234/v1", help="LM Studio API base URL.")
    parser.add_argument("--model", help="Override LM Studio loaded model ID.")
    parser.add_argument("--json", action="store_true", help="Print raw JSON response (for desktop pet frontends).")
    parser.add_argument("--strict-schema", action="store_true", help="Enable LM Studio JSON Schema structured output.")
    parser.add_argument("--max-history", type=int, default=8, help="Max dialogue turns kept in interactive mode.")
    args = parser.parse_args()

    model_id = f"my-{args.pet}"
    preset = load_preset(model_id)
    preferred = args.model or preset["gguf_filename"].removesuffix(".gguf")
    active_model = args.model or resolve_lm_studio_model(args.api_base, preferred, model_id)
    schema = preset.get("json_schema") if args.strict_schema else None
    schema_name = "DracaeneReply" if args.pet == "dracaene" else "FairyReply"

    def send(messages: list[dict[str, str]]) -> str:
        return chat_lm_studio(
            api_base=args.api_base,
            model=active_model,
            messages=messages,
            params=preset["inference_params"],
            enable_thinking=False,
            json_schema=schema,
            schema_name=schema_name,
        )

    sys_msg = {"role": "system", "content": preset["system_prompt"]}
    if args.prompt:
        raw = send([sys_msg, {"role": "user", "content": args.prompt}])
        print(format_reply(model_id, raw, args.json))
        return 0

    label = "德蕾琪娜" if args.pet == "dracaene" else "Fairy"
    print(f"已连接 {label} ({active_model} @ {args.api_base})，输入 exit 退出。")
    history: list[dict[str, str]] = []
    while True:
        try:
            user_text = input("\n你：").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_text or user_text.lower() in ("exit", "quit", "q"):
            break
        history.append({"role": "user", "content": user_text})
        trimmed = history[-(args.max_history * 2):]
        raw = send([sys_msg, *trimmed])
        print(format_reply(model_id, raw, args.json))
        history.append({"role": "assistant", "content": raw.strip()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
