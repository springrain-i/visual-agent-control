from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any


SUPPORTED_ACTIONS = {"open_url", "left_click", "type", "scroll", "wait", "terminate", "key"}


@dataclass(frozen=True)
class ParsedToolCall:
    raw_output: str
    tool_call: dict[str, Any] | None
    thought: str | None
    valid_json: bool
    valid_action: bool
    errors: list[str] = field(default_factory=list)

    @property
    def action_name(self) -> str | None:
        if not self.tool_call:
            return None
        arguments = self.tool_call.get("arguments")
        if not isinstance(arguments, dict):
            return None
        action = arguments.get("action")
        return action if isinstance(action, str) else None

    def simplified_action(self) -> dict[str, Any] | None:
        if not self.tool_call or not self.valid_action:
            return None
        arguments = self.tool_call["arguments"]
        action = arguments["action"]
        if action == "open_url":
            return {"action": action, "url": arguments["url"]}
        if action == "left_click":
            return {"action": action, "coordinate": arguments["coordinate"]}
        if action == "type":
            return {"action": action, "text": arguments["text"]}
        if action == "scroll":
            return {"action": action, "pixels": arguments["pixels"]}
        if action == "wait":
            return {"action": action, "time": arguments["time"]}
        if action == "terminate":
            return {"action": action, "status": arguments["status"]}
        if action == "key":
            return {"action": action, "keys": arguments["keys"]}
        return {"action": action}


def parse_tool_call(raw_output: str) -> ParsedToolCall:
    """Parse one Qwen-style computer_use tool call from model output.

    The parser accepts extra natural-language text around the tool call, but it
    validates the inner JSON and the simplified action schema strictly.
    """
    errors: list[str] = []
    thought = _extract_thought(raw_output)
    json_text = _extract_json_payload(raw_output)
    if json_text is None:
        return ParsedToolCall(
            raw_output=raw_output,
            tool_call=None,
            thought=thought,
            valid_json=False,
            valid_action=False,
            errors=["no JSON object found in model output"],
        )

    try:
        tool_call = json.loads(json_text)
    except json.JSONDecodeError as exc:
        return ParsedToolCall(
            raw_output=raw_output,
            tool_call=None,
            thought=thought,
            valid_json=False,
            valid_action=False,
            errors=[f"invalid JSON: {exc.msg}"],
        )

    errors.extend(_validate_tool_call(tool_call))
    return ParsedToolCall(
        raw_output=raw_output,
        tool_call=tool_call,
        thought=thought,
        valid_json=True,
        valid_action=not errors,
        errors=errors,
    )


def _extract_thought(raw_output: str) -> str | None:
    think_match = re.search(r"<think>\s*(.*?)\s*</think>", raw_output, flags=re.S)
    if not think_match:
        return None
    thought = think_match.group(1).strip()
    return thought or None


def _extract_json_payload(raw_output: str) -> str | None:
    tag_match = re.search(r"<tool_call>\s*(.*?)\s*</tool_call>", raw_output, flags=re.S)
    if tag_match:
        return _strip_code_fence(tag_match.group(1).strip())

    stripped = _strip_code_fence(raw_output.strip())
    decoder = json.JSONDecoder()
    for index, char in enumerate(stripped):
        if char != "{":
            continue
        try:
            _, end = decoder.raw_decode(stripped[index:])
        except json.JSONDecodeError:
            continue
        return stripped[index : index + end]
    return None


def _strip_code_fence(text: str) -> str:
    text = text.strip()
    fence_match = re.match(r"```(?:json|xml)?\s*(.*?)\s*```$", text, flags=re.S | re.I)
    if fence_match:
        return fence_match.group(1).strip()
    return text


def _validate_tool_call(tool_call: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(tool_call, dict):
        return ["tool call must be a JSON object"]
    if tool_call.get("name") != "computer_use":
        errors.append("name must be computer_use")
    arguments = tool_call.get("arguments")
    if not isinstance(arguments, dict):
        return errors + ["arguments must be an object"]

    action = arguments.get("action")
    if action not in SUPPORTED_ACTIONS:
        return errors + [f"unsupported action: {action!r}"]

    if action == "open_url":
        url = arguments.get("url")
        if not isinstance(url, str) or not url.strip():
            errors.append("open_url requires non-empty string url")
    elif action == "left_click":
        coordinate = arguments.get("coordinate")
        if not _is_coordinate(coordinate):
            errors.append("left_click requires coordinate [x, y] within 0..1000")
    elif action == "type":
        if not isinstance(arguments.get("text"), str):
            errors.append("type requires string text")
    elif action == "scroll":
        if not isinstance(arguments.get("pixels"), int | float):
            errors.append("scroll requires numeric pixels")
    elif action == "wait":
        time = arguments.get("time")
        if not isinstance(time, int | float) or time < 0:
            errors.append("wait requires non-negative numeric time")
    elif action == "terminate":
        if arguments.get("status") not in {"success", "failure"}:
            errors.append("terminate requires status success or failure")
    elif action == "key":
        keys = arguments.get("keys")
        if not isinstance(keys, list) or not all(isinstance(key, str) for key in keys):
            errors.append("key requires keys as a list of strings")
    return errors


def _is_coordinate(value: Any) -> bool:
    if not isinstance(value, list) or len(value) != 2:
        return False
    return all(isinstance(v, int | float) and 0 <= v <= 1000 for v in value)
