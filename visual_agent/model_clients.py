from __future__ import annotations

import json
from typing import Any, Callable, Protocol


class ModelClient(Protocol):
    def predict(self, image_path: str, task: str, history: list[dict[str, Any]], prompt: str) -> str:
        """Return raw model output, usually a Qwen-style <tool_call> block."""


class MockModelClient:
    """Deterministic model client for local closed-loop testing."""

    def __init__(self, actions: list[dict[str, Any]]) -> None:
        self.actions = actions
        self.index = 0

    def predict(self, image_path: str, task: str, history: list[dict[str, Any]], prompt: str) -> str:
        if self.index < len(self.actions):
            item = self.actions[self.index]
            self.index += 1
        else:
            item = {"name": "computer_use", "arguments": {"action": "terminate", "status": "failure"}}

        thought = None
        action = item
        if "target" in item:
            action = item["target"]
            thought = item.get("thought")
        elif "name" in item:
            thought = item.get("thought")

        thought_text = thought or f"Step {self.index}: choose the next browser action."
        return (
            "<think>\n"
            + thought_text
            + "\n</think>\n\n<tool_call>\n"
            + json.dumps(action, ensure_ascii=False, separators=(",", ":"))
            + "\n</tool_call>"
        )


class FunctionModelClient:
    """Adapter for a future wh-provided model_predict function."""

    def __init__(
        self,
        predict_fn: Callable[[str, str, list[dict[str, Any]], str], str]
        | Callable[[str, str, list[dict[str, Any]]], str],
    ) -> None:
        self.predict_fn = predict_fn

    def predict(self, image_path: str, task: str, history: list[dict[str, Any]], prompt: str) -> str:
        try:
            return self.predict_fn(image_path, task, history, prompt)  # type: ignore[misc]
        except TypeError:
            return self.predict_fn(image_path, task, history)  # type: ignore[misc]
