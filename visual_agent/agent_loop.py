from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .action_visualizer import ActionVisualizer
from .executor import ActionExecutor
from .model_clients import ModelClient
from .prompt_templates import render_user_prompt
from .tool_call_parser import parse_tool_call


SuccessChecker = Callable[[Any, "AgentTask", list[dict[str, Any]]], tuple[bool, str | None]]


@dataclass(frozen=True)
class AgentTask:
    task_id: str
    instruction: str
    start_url: str | None = None
    max_steps: int = 8
    image_size: tuple[int, int] = (1280, 720)


@dataclass
class AgentRunResult:
    task_id: str
    success: bool
    steps: list[dict[str, Any]] = field(default_factory=list)
    failure_reason: str | None = None
    log_path: Path | None = None


class AgentLoop:
    def __init__(
        self,
        model: ModelClient,
        executor: ActionExecutor,
        run_dir: str | Path,
        success_checker: SuccessChecker | None = None,
        visualizer: ActionVisualizer | None = None,
    ) -> None:
        self.model = model
        self.executor = executor
        self.run_dir = Path(run_dir)
        self.success_checker = success_checker
        self.visualizer = visualizer

    def run(self, task: AgentTask) -> AgentRunResult:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        if task.start_url and hasattr(self.executor.page, "goto"):
            self.executor.page.goto(task.start_url)

        history: list[dict[str, Any]] = []
        steps: list[dict[str, Any]] = []
        success = False
        failure_reason: str | None = None

        for step_id in range(task.max_steps):
            image_path = self.run_dir / f"step_{step_id:03d}.png"
            self.executor.screenshot(image_path)
            prompt = render_user_prompt(task.instruction, history)
            raw_output = self.model.predict(str(image_path), task.instruction, history, prompt)
            parsed = parse_tool_call(raw_output)

            step_log: dict[str, Any] = {
                "step_id": step_id,
                "image": str(image_path),
                "prompt": prompt,
                "raw_model_output": raw_output,
                "model_thought": parsed.thought,
                "parsed_action": parsed.tool_call,
                "valid_json": parsed.valid_json,
                "valid_action": parsed.valid_action,
                "parse_errors": parsed.errors,
                "executed": False,
                "error": None,
                "visualization": None,
                "visualization_image": None,
                "visualization_error": None,
            }

            if not parsed.tool_call or not parsed.valid_action:
                failure_reason = "invalid_model_output"
                step_log["error"] = "; ".join(parsed.errors)
                steps.append(step_log)
                break

            if self.visualizer:
                try:
                    visualization = self.visualizer.show_action(parsed.tool_call, parsed.thought, step_id)
                    if visualization:
                        step_log["visualization"] = {
                            "step_id": visualization.step_id,
                            "action": visualization.action,
                            "detail": visualization.detail,
                            "thought": visualization.thought,
                            "pixel": visualization.pixel,
                        }
                        visual_path = self.run_dir / f"step_{step_id:03d}_visual.png"
                        self.visualizer.pause()
                        self.executor.screenshot(visual_path)
                        step_log["visualization_image"] = str(visual_path)
                except Exception as exc:  # noqa: BLE001 - visualization must not block task execution
                    step_log["visualization_error"] = str(exc)

            execution = self.executor.execute(parsed.tool_call)
            step_log["executed"] = execution.executed
            step_log["error"] = execution.error
            steps.append(step_log)

            if self.visualizer:
                self.visualizer.pause()
                if not execution.terminated:
                    self.visualizer.clear()

            simplified = parsed.simplified_action()
            if simplified:
                history.append(simplified)

            if not execution.executed:
                failure_reason = "execution_error"
                break

            if execution.terminated:
                success = execution.terminate_status == "success"
                failure_reason = None if success else "model_terminated_failure"
                if success and self.success_checker:
                    success, reason = self.success_checker(self.executor.page, task, history)
                    failure_reason = None if success else reason or "success_checker_failed"
                break

            if self.success_checker:
                success, reason = self.success_checker(self.executor.page, task, history)
                if success:
                    failure_reason = None
                    break
                failure_reason = reason

        if not success and failure_reason is None:
            failure_reason = "max_steps_exceeded"

        result = AgentRunResult(
            task_id=task.task_id,
            success=success,
            steps=steps,
            failure_reason=failure_reason,
        )
        result.log_path = self._write_log(task, result)
        return result

    def _write_log(self, task: AgentTask, result: AgentRunResult) -> Path:
        log_path = self.run_dir / "run_log.json"
        payload = {
            "task_id": task.task_id,
            "task": task.instruction,
            "success": result.success,
            "max_steps": task.max_steps,
            "steps": result.steps,
            "failure_reason": result.failure_reason,
        }
        log_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return log_path
