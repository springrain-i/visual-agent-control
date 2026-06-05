import json
from pathlib import Path

from visual_agent.action_visualizer import ActionVisualizer
from visual_agent.agent_loop import AgentLoop, AgentTask
from visual_agent.executor import ActionExecutor, normalized_to_pixel
from visual_agent.fake_page import FakePage
from visual_agent.model_clients import MockModelClient


def test_normalized_to_pixel() -> None:
    assert normalized_to_pixel([500, 500], (1280, 720)) == (640, 360)
    assert normalized_to_pixel([1000, 0], (1280, 720)) == (1280, 0)


def test_agent_loop_with_mock_model(tmp_path: Path) -> None:
    page = FakePage()
    task = AgentTask(
        task_id="demo",
        instruction="Click and finish.",
        start_url="http://localhost/demo",
        max_steps=4,
        image_size=(1000, 1000),
    )
    model = MockModelClient(
        [
            {"name": "computer_use", "arguments": {"action": "open_url", "url": "http://localhost/demo"}},
            {"name": "computer_use", "arguments": {"action": "left_click", "coordinate": [250, 750]}},
            {"name": "computer_use", "arguments": {"action": "terminate", "status": "success"}},
        ]
    )
    executor = ActionExecutor(page, image_size=task.image_size)
    result = AgentLoop(model, executor, tmp_path / "run").run(task)

    assert result.success
    assert result.log_path is not None
    payload = json.loads(result.log_path.read_text(encoding="utf-8"))
    assert payload["success"] is True
    assert payload["steps"][0]["valid_action"] is True
    assert payload["steps"][0]["model_thought"]
    assert {"action": "left_click", "pixel": [250, 750]} in page.actions
    assert {"action": "open_url", "url": "http://localhost/demo"} in page.actions


class VisualFakePage(FakePage):
    def __init__(self) -> None:
        super().__init__()
        self.overlay_payloads: list[dict] = []
        self.waits: list[int] = []

    def evaluate(self, script: str, payload: dict | None = None) -> None:
        if payload:
            self.overlay_payloads.append(payload)

    def wait_for_timeout(self, milliseconds: int) -> None:
        self.waits.append(milliseconds)


def test_agent_loop_records_action_visualization(tmp_path: Path) -> None:
    page = VisualFakePage()
    task = AgentTask(
        task_id="visual-demo",
        instruction="Click and finish.",
        max_steps=2,
        image_size=(1000, 1000),
    )
    model = MockModelClient(
        [
            {
                "thought": "The target button is visible, so I should click it.",
                "target": {
                    "name": "computer_use",
                    "arguments": {"action": "left_click", "coordinate": [300, 200]},
                },
            },
            {"name": "computer_use", "arguments": {"action": "terminate", "status": "success"}},
        ]
    )
    executor = ActionExecutor(page, image_size=task.image_size)
    visualizer = ActionVisualizer(page, image_size=task.image_size, pause_ms=10)
    result = AgentLoop(model, executor, tmp_path / "run", visualizer=visualizer).run(task)

    assert result.success
    assert page.overlay_payloads[0]["action"] == "left_click"
    assert page.overlay_payloads[0]["pixel"] == [300, 200]
    assert "target button is visible" in page.overlay_payloads[0]["thought"]

    assert result.log_path is not None
    payload = json.loads(result.log_path.read_text(encoding="utf-8"))
    first_step = payload["steps"][0]
    assert first_step["visualization"]["action"] == "left_click"
    assert first_step["visualization"]["pixel"] == [300, 200]
    assert Path(first_step["visualization_image"]).exists()
