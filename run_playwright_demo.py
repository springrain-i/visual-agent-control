from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

from visual_agent.agent_loop import AgentLoop, AgentTask
from visual_agent.executor import ActionExecutor
from visual_agent.model_clients import MockModelClient


def find_edge() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    raise FileNotFoundError("Microsoft Edge executable not found")


def build_demo_page(path: Path) -> None:
    path.write_text(
        """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Visual Agent Demo</title>
  <style>
    body { font-family: Segoe UI, sans-serif; margin: 48px; }
    input, button { font-size: 18px; padding: 10px 12px; }
    #result { margin-top: 24px; font-size: 20px; color: #07564f; }
  </style>
</head>
<body>
  <h1>Mock Search</h1>
  <input id="search" placeholder="Search product" autofocus>
  <button id="submit">Search</button>
  <div id="result"></div>
  <script>
    document.getElementById("submit").onclick = () => {
      const value = document.getElementById("search").value;
      document.getElementById("result").textContent = "First product: " + value;
      document.body.dataset.done = "yes";
    };
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )


def main() -> None:
    page_path = Path("playwright_demo_page.html").resolve()
    build_demo_page(page_path)

    # Coordinates are normalized to 0..1000 for a 1280x720 viewport.
    actions = [
        {
            "thought": "The browser should first open the local demo shopping page.",
            "target": {
                "name": "computer_use",
                "arguments": {"action": "open_url", "url": page_path.as_uri()},
            },
        },
        {"name": "computer_use", "arguments": {"action": "left_click", "coordinate": [130, 167]}},
        {"name": "computer_use", "arguments": {"action": "type", "text": "headphones"}},
        {"name": "computer_use", "arguments": {"action": "left_click", "coordinate": [250, 167]}},
        {"name": "computer_use", "arguments": {"action": "terminate", "status": "success"}},
    ]
    task = AgentTask(
        task_id="playwright_mock_search_001",
        instruction="Search for headphones and open the first product.",
        start_url=None,
        max_steps=8,
        image_size=(1280, 720),
    )

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=find_edge())
        page = browser.new_page(viewport={"width": task.image_size[0], "height": task.image_size[1]})
        model = MockModelClient(actions)
        executor = ActionExecutor(page, image_size=task.image_size)
        loop = AgentLoop(model=model, executor=executor, run_dir=Path("trajectory_logs") / task.task_id)
        result = loop.run(task)
        page_done = page.locator("body").get_attribute("data-done")
        browser.close()

    print(f"success={result.success}")
    print(f"page_done={page_done}")
    print(f"failure_reason={result.failure_reason}")
    print(f"log_path={result.log_path}")


if __name__ == "__main__":
    main()
