from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


class PageLike(Protocol):
    def screenshot(self, path: str) -> Any: ...


@dataclass(frozen=True)
class ExecutionResult:
    executed: bool
    error: str | None = None
    terminated: bool = False
    terminate_status: str | None = None


def normalized_to_pixel(coordinate: list[int | float], image_size: tuple[int, int]) -> tuple[int, int]:
    width, height = image_size
    x = round(float(coordinate[0]) / 1000 * width)
    y = round(float(coordinate[1]) / 1000 * height)
    return x, y


class ActionExecutor:
    """Execute parsed computer_use actions against a Playwright-like page."""

    def __init__(self, page: Any, image_size: tuple[int, int] = (1280, 720)) -> None:
        self.page = page
        self.image_size = image_size

    def screenshot(self, path: str | Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=str(path))

    def execute(self, tool_call: dict[str, Any]) -> ExecutionResult:
        try:
            arguments = tool_call["arguments"]
            action = arguments["action"]
            if action == "open_url":
                self._open_url(arguments["url"])
            elif action == "left_click":
                x, y = normalized_to_pixel(arguments["coordinate"], self.image_size)
                self._click(x, y)
            elif action == "type":
                self._type(arguments["text"])
            elif action == "scroll":
                self._scroll(arguments["pixels"])
            elif action == "wait":
                self._wait(arguments["time"])
            elif action == "terminate":
                return ExecutionResult(
                    executed=True,
                    terminated=True,
                    terminate_status=arguments.get("status"),
                )
            elif action == "key":
                self._key(arguments["keys"])
            else:
                return ExecutionResult(executed=False, error=f"unsupported action {action!r}")
            return ExecutionResult(executed=True)
        except Exception as exc:  # noqa: BLE001 - execution layer must log failures, not crash the loop
            return ExecutionResult(executed=False, error=str(exc))

    def _open_url(self, url: str) -> None:
        if hasattr(self.page, "goto"):
            self.page.goto(url)
            return
        raise RuntimeError("page does not support open_url")

    def _click(self, x: int, y: int) -> None:
        mouse = getattr(self.page, "mouse", None)
        if mouse and hasattr(mouse, "click"):
            mouse.click(x, y)
            return
        if hasattr(self.page, "click_at"):
            self.page.click_at(x, y)
            return
        raise RuntimeError("page does not support click")

    def _type(self, text: str) -> None:
        keyboard = getattr(self.page, "keyboard", None)
        if keyboard and hasattr(keyboard, "type"):
            keyboard.type(text)
            return
        if hasattr(self.page, "type_text"):
            self.page.type_text(text)
            return
        raise RuntimeError("page does not support type")

    def _scroll(self, pixels: int | float) -> None:
        mouse = getattr(self.page, "mouse", None)
        if mouse and hasattr(mouse, "wheel"):
            mouse.wheel(0, pixels)
            return
        if hasattr(self.page, "scroll_by"):
            self.page.scroll_by(pixels)
            return
        raise RuntimeError("page does not support scroll")

    def _wait(self, seconds: int | float) -> None:
        if hasattr(self.page, "wait_for_timeout"):
            self.page.wait_for_timeout(int(seconds * 1000))
            return
        time.sleep(float(seconds))

    def _key(self, keys: list[str]) -> None:
        keyboard = getattr(self.page, "keyboard", None)
        if keyboard and hasattr(keyboard, "press"):
            for key in keys:
                keyboard.press(key)
            return
        if hasattr(self.page, "press_keys"):
            self.page.press_keys(keys)
            return
        raise RuntimeError("page does not support key")
