from __future__ import annotations

from typing import Any


SYSTEM_PROMPT = (
    "You are a GUI computer-use agent. You can control a browser by calling "
    "the computer_use tool. You must output exactly one tool call in the "
    "required XML format. Coordinates are normalized to a 1000 by 1000 screen."
)


ACTION_SCHEMA = """Available actions:
- open_url(url)
- left_click(coordinate)
- type(text)
- scroll(pixels)
- wait(time)
- key(keys)
- terminate(status)
"""


def render_user_prompt(task: str, history: list[dict[str, Any]]) -> str:
    history_text = render_history(history)
    return (
        f"Task:\n{task}\n\n"
        f"Previous actions:\n{history_text}\n\n"
        f"{ACTION_SCHEMA}\n"
        "Given the current screenshot, output a short <think>...</think> and the next computer_use tool call."
    )


def render_history(history: list[dict[str, Any]]) -> str:
    if not history:
        return "None."
    lines: list[str] = []
    for index, action in enumerate(history, start=1):
        name = action.get("action")
        if name == "open_url":
            lines.append(f'{index}. open_url "{action.get("url", "")}"')
        elif name == "left_click":
            lines.append(f"{index}. left_click at {action.get('coordinate')}")
        elif name == "type":
            lines.append(f'{index}. type "{action.get("text", "")}"')
        elif name == "scroll":
            lines.append(f"{index}. scroll {action.get('pixels')}")
        elif name == "wait":
            lines.append(f"{index}. wait {action.get('time')}")
        elif name == "terminate":
            lines.append(f"{index}. terminate {action.get('status')}")
        elif name == "key":
            lines.append(f"{index}. key {action.get('keys')}")
        else:
            lines.append(f"{index}. {action}")
    return "\n".join(lines)
