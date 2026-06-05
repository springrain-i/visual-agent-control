from __future__ import annotations

import base64
from pathlib import Path
from typing import Any


_PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)


class FakePage:
    """Tiny Playwright-like page used for local tests before real web tasks exist."""

    def __init__(self) -> None:
        self.url: str | None = None
        self.actions: list[dict[str, Any]] = []

    def goto(self, url: str) -> None:
        self.url = url
        self.actions.append({"action": "open_url", "url": url})

    def screenshot(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(_PNG_1X1)
        self.actions.append({"action": "screenshot", "path": path})

    def click_at(self, x: int, y: int) -> None:
        self.actions.append({"action": "left_click", "pixel": [x, y]})

    def type_text(self, text: str) -> None:
        self.actions.append({"action": "type", "text": text})

    def scroll_by(self, pixels: int | float) -> None:
        self.actions.append({"action": "scroll", "pixels": pixels})

    def press_keys(self, keys: list[str]) -> None:
        self.actions.append({"action": "key", "keys": keys})
