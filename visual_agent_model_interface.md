# Visual Agent Model Interface

This project uses a Qwen3-VL/Qwen4B-compatible browser-agent interface. The
final inference workflow is step-wise closed-loop control, not one-shot
trajectory planning.

## Runtime Loop

The frontend user only enters a natural-language task. The backend then repeats
this loop until success, failure, or `max_steps`:

```text
current screenshot + task + page metadata + history
-> model_predict(...)
-> one computer_use action
-> Playwright executes the action
-> new screenshot
```

The model must not receive hidden page-specific coordinates or a handcrafted
task route. It should decide the next action from the current screenshot and
the visible interaction history.

## Model Input

At each step, the backend builds:

```json
{
  "task": "打开商城，搜索 USB，进入商品详情页，并把商品加入购物车。",
  "screenshot_path": "runtime/visual_agent/agent_step_003.png",
  "page": {
    "url": "file:///.../TestWeb/shop/pages/index.html",
    "title": "电商商城 - Shop",
    "viewport": { "width": 1280, "height": 720 }
  },
  "history": [
    {
      "action": "left_click",
      "arguments": { "coordinate": [244, 585] },
      "executed": true
    }
  ],
  "available_actions": {
    "open_url": { "url": "string" },
    "left_click": { "coordinate": "[x,y] normalized 0..1000" },
    "type": { "text": "string" },
    "key": { "keys": ["Enter"] },
    "scroll": { "pixels": 500 },
    "wait": { "time": 1 },
    "terminate": { "status": "success|failure" }
  }
}
```

The screenshot is passed as a visual attachment when the provider supports
images.

## Model Output

The model returns exactly one next action:

```json
{
  "thought": "The shop page is visible and the search box is at the top, so I should click it.",
  "tool_call": {
    "name": "computer_use",
    "arguments": {
      "action": "left_click",
      "coordinate": [523, 58]
    }
  }
}
```

`coordinate` uses the 0..1000 normalized screenshot coordinate convention. When
the task is complete, the model should return:

```json
{
  "thought": "The cart badge shows the item has been added, so the task is complete.",
  "tool_call": {
    "name": "computer_use",
    "arguments": {
      "action": "terminate",
      "status": "success"
    }
  }
}
```

## Current Demo Provider

Current provider: `codex-exec`, used only to simulate the future 4B model. It is
called once per agent step through `/api/agent/next`.

Future provider: replace `CodexStepModel.predict_next(...)` with:

```python
def model_predict(image_path: str, task: str, history: list[dict], prompt: str) -> str:
    ...
```

The return value can be raw Qwen thinking plus a single computer-use tool call:

```xml
<think>
The current screenshot shows the search results. I should open the first product.
</think>

<tool_call>
{"name":"computer_use","arguments":{"action":"left_click","coordinate":[155,702]}}
</tool_call>
```

The important contract is one observation in, one action out. Multi-step
`actions[]` plans are only useful for offline mock trajectories and should not
be treated as the final deployed inference interface.
