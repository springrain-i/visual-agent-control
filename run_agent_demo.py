from __future__ import annotations

from pathlib import Path

from visual_agent.agent_loop import AgentLoop, AgentTask
from visual_agent.executor import ActionExecutor
from visual_agent.fake_page import FakePage
from visual_agent.model_clients import MockModelClient


def main() -> None:
    actions = [
        {
            "thought": "The browser is not on the task site yet, so I should open the demo search page.",
            "target": {
                "name": "computer_use",
                "arguments": {"action": "open_url", "url": "http://localhost/mock-search"},
            },
        },
        {"name": "computer_use", "arguments": {"action": "left_click", "coordinate": [300, 200]}},
        {"name": "computer_use", "arguments": {"action": "type", "text": "headphones"}},
        {"name": "computer_use", "arguments": {"action": "scroll", "pixels": -400}},
        {"name": "computer_use", "arguments": {"action": "terminate", "status": "success"}},
    ]
    task = AgentTask(
        task_id="mock_search_001",
        instruction="Search for headphones and open the first product.",
        start_url="http://localhost/mock-search",
        max_steps=8,
    )
    page = FakePage()
    model = MockModelClient(actions)
    executor = ActionExecutor(page, image_size=task.image_size)
    loop = AgentLoop(model=model, executor=executor, run_dir=Path("trajectory_logs") / task.task_id)
    result = loop.run(task)

    print(f"success={result.success}")
    print(f"failure_reason={result.failure_reason}")
    print(f"log_path={result.log_path}")


if __name__ == "__main__":
    main()
