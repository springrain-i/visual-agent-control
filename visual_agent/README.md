# Visual Agent Loop Scaffold

This is the `sqx` side of the project: closed-loop agent execution.

The current code does not require a real Qwen model. It runs with a mock model
first, so parser / executor / logging can be tested before `model_predict` is
ready.

## Current Modules

- `tool_call_parser.py`: parses Qwen-style `<tool_call>...</tool_call>` output.
- `executor.py`: executes `left_click`, `type`, `scroll`, `wait`, `terminate`, and optional `key`.
- `prompt_templates.py`: renders `task + history + action schema`.
- `agent_loop.py`: observe -> predict -> parse -> execute -> log loop.
- `model_clients.py`: mock client and future function adapter.
- `action_visualizer.py`: injects an on-page overlay for model thoughts and action markers.
- `fake_page.py`: local test page without Playwright.

## Run Local Demo

From project root:

```bash
python run_agent_demo.py
```

Expected output:

```text
success=True
failure_reason=None
log_path=trajectory_logs\mock_search_001\run_log.json
```

## Run Playwright Demo

This uses Python Playwright with the system Microsoft Edge executable. It does
not require Playwright's bundled Chromium browser.

```bash
python run_playwright_demo.py
```

Expected output:

```text
success=True
page_done=yes
failure_reason=None
log_path=trajectory_logs\playwright_mock_search_001\run_log.json
```

## Run TestWeb Visual Demo

This drives CJH's TestWeb shop task with expected Qwen-style outputs. It also
enables the on-page visualizer so every model action is visible during recording:

- top overlay: current step, action, action parameters, and model `<think>`;
- click action: pulsing marker at the target coordinate;
- type/key/scroll/wait/terminate: bottom action toast;
- clean model screenshots: `step_XXX.png`;
- review screenshots with overlay: `step_XXX_visual.png`;
- recording: `trajectory_logs\testweb_shop_usb_add_cart\video\*.webm`.

```bash
python run_testweb_expected_demo.py
```

Expected output:

```text
success=True
failure_reason=None
final_url=file:///.../web_tasks/TestWeb/shop/pages/product.html?id=4
cart_badge=1
log_path=trajectory_logs\testweb_shop_usb_add_cart\run_log.json
video_path=trajectory_logs\testweb_shop_usb_add_cart\video\...
```

## Run Tests

```bash
python -m pytest -q
```

## Future Model Interface

When the training side is ready, provide either:

```python
def model_predict(image_path: str, task: str, history: list[dict]) -> str:
    ...
```

or:

```python
def model_predict(image_path: str, task: str, history: list[dict], prompt: str) -> str:
    ...
```

Return raw Qwen thinking + computer-use output:

```xml
<think>
The page is open and the search box is visible. I should click it first.
</think>

<tool_call>
{"name":"computer_use","arguments":{"action":"left_click","coordinate":[523,411]}}
</tool_call>
```

Then wrap it with:

```python
from visual_agent.model_clients import FunctionModelClient

model = FunctionModelClient(model_predict)
```

No change should be needed in `AgentLoop`.

## Supported Action Subset

- `open_url(url)`
- `left_click(coordinate)`
- `type(text)`
- `scroll(pixels)`
- `wait(time)`
- `key(keys)`
- `terminate(status)`

The parser preserves the model's `<think>...</think>` content in each run log as
`model_thought`.
