from __future__ import annotations

import atexit
import json
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from visual_agent.executor import ActionExecutor, normalized_to_pixel


HOST = "127.0.0.1"
PORT = 8765
VIEWPORT = (1280, 720)
DEFAULT_URL = (Path(__file__).resolve().parent / "web_tasks" / "TestWeb" / "index.html").as_uri()
ROOT_DIR = Path(__file__).resolve().parent
RUNTIME_DIR = ROOT_DIR / "runtime" / "visual_agent"
CODEX_EXE = ROOT_DIR / "tools" / "codex.exe"
ACTION_SCHEMA = ROOT_DIR / "visual_agent_model_output.schema.json"
CODEX_PROXY = "http://127.0.0.1:7890"
AGENT_MAX_STEPS = 12


def find_edge() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    return None


def tool(action: str, thought: str, **arguments: Any) -> dict[str, Any]:
    return {
        "thought": thought,
        "tool": {
            "name": "computer_use",
            "arguments": {"action": action, **arguments},
        },
    }


MOCK_STEPS = [
    tool("open_url", "The browser is blank, so I should open the TestWeb workbench first.", url=DEFAULT_URL),
    tool("left_click", "The workbench shows the ecommerce shop card. I should enter the shop module.", coordinate=[246, 580]),
    tool("left_click", "The shop homepage is open and the search box is visible in the navbar. I should focus it.", coordinate=[561, 42]),
    tool("type", "The search input is focused. I should type the product keyword USB.", text="USB"),
    tool("key", "The keyword has been entered. I should press Enter to submit the search.", keys=["Enter"]),
    tool("left_click", "The search result page shows one matching product. I should click the view details button.", coordinate=[157, 703]),
    tool("left_click", "The USB-C charger detail page is open. I should click Add to Cart.", coordinate=[722, 736]),
    tool("terminate", "The cart badge shows one item, so the task is complete.", status="success"),
]


def build_model_input(task: str, state: dict[str, Any], screenshot_path: Path) -> dict[str, Any]:
    return {
        "task": task,
        "screenshot_path": str(screenshot_path),
        "page": {
            "url": state.get("url", ""),
            "title": state.get("title", ""),
            "viewport": state.get("viewport", {"width": VIEWPORT[0], "height": VIEWPORT[1]}),
        },
        "history": state.get("history", []),
        "available_actions": {
            "open_url": {"url": "string"},
            "left_click": {"coordinate": "[x,y] normalized 0..1000"},
            "type": {"text": "string"},
            "key": {"keys": ["Enter"]},
            "scroll": {"pixels": 500},
            "wait": {"time": 1},
            "terminate": {"status": "success|failure"},
        },
    }


def extract_json_object(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`")
        if stripped.lower().startswith("json"):
            stripped = stripped[4:].strip()
    decoder = json.JSONDecoder()
    for index, char in enumerate(stripped):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(stripped[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise ValueError("model output did not contain a JSON object")


def normalize_tool_call(tool_call: dict[str, Any]) -> dict[str, Any]:
    arguments = tool_call.get("arguments", {})
    cleaned_arguments = {key: value for key, value in arguments.items() if value is not None}
    if cleaned_arguments.get("action") == "key":
        cleaned_arguments["keys"] = [
            "Enter" if str(key).upper() == "ENTER" else str(key)
            for key in cleaned_arguments.get("keys", [])
        ]
    return {
        "name": tool_call.get("name", "computer_use"),
        "arguments": cleaned_arguments,
    }


class CodexStepModel:
    provider = "codex-exec"

    def __init__(self, timeout_seconds: int = 90) -> None:
        self.timeout_seconds = timeout_seconds

    def predict_next(self, task: str, state: dict[str, Any], screenshot_path: Path) -> dict[str, Any]:
        model_input = build_model_input(task, state, screenshot_path)
        if not CODEX_EXE.exists():
            return self._failure("tools/codex.exe not found", model_input)

        prompt = self._build_prompt(model_input)
        output_path = RUNTIME_DIR / "codex_step_output.json"
        error_path = RUNTIME_DIR / "codex_step_error.log"
        if output_path.exists():
            output_path.unlink()
        if error_path.exists():
            error_path.unlink()
        command = [
            str(CODEX_EXE),
            "-a",
            "never",
            "--sandbox",
            "read-only",
            "-c",
            "notify=[]",
            "exec",
            "-C",
            str(ROOT_DIR),
            "--skip-git-repo-check",
            "--ephemeral",
            "--ignore-rules",
            "--color",
            "never",
            "--output-schema",
            str(ACTION_SCHEMA),
            "-i",
            str(screenshot_path),
            "-o",
            str(output_path),
            prompt,
        ]
        try:
            with error_path.open("w", encoding="utf-8") as error_file:
                process = subprocess.Popen(
                    command,
                    cwd=str(ROOT_DIR),
                    env=self._codex_env(),
                    text=True,
                    stdout=subprocess.DEVNULL,
                    stderr=error_file,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                try:
                    returncode = process.wait(timeout=self.timeout_seconds)
                except subprocess.TimeoutExpired:
                    self._kill_process_tree(process.pid)
                    raise TimeoutError(f"codex exec exceeded {self.timeout_seconds}s") from None
            raw_output = output_path.read_text(encoding="utf-8") if output_path.exists() else ""
            stderr_text = error_path.read_text(encoding="utf-8") if error_path.exists() else ""
            if returncode != 0 and not raw_output.strip():
                raise RuntimeError(f"codex exec failed rc={returncode}: {stderr_text[-600:]}")
            parsed = extract_json_object(raw_output)
            tool_call = parsed.get("tool_call")
            if not isinstance(tool_call, dict):
                raise ValueError("codex output did not contain tool_call")
            parsed["tool_call"] = normalize_tool_call(tool_call)
            parsed["provider"] = self.provider
            parsed["model_input"] = model_input
            parsed["raw_model_output"] = raw_output
            parsed["codex_stderr_tail"] = stderr_text[-1200:]
            return parsed
        except Exception as exc:  # noqa: BLE001
            return self._failure(f"codex-exec failed: {exc}", model_input)

    def _kill_process_tree(self, pid: int) -> None:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )

    def _codex_env(self) -> dict[str, str]:
        env = os.environ.copy()
        env.setdefault("HTTP_PROXY", CODEX_PROXY)
        env.setdefault("HTTPS_PROXY", CODEX_PROXY)
        env.setdefault("ALL_PROXY", CODEX_PROXY)
        return env

    def _failure(self, reason: str, model_input: dict[str, Any]) -> dict[str, Any]:
        return {
            "thought": reason,
            "tool_call": {
                "name": "computer_use",
                "arguments": {"action": "terminate", "status": "failure"},
            },
            "provider": self.provider,
            "provider_note": reason,
            "model_input": model_input,
        }

    def _build_prompt(self, model_input: dict[str, Any]) -> str:
        return (
            "You are simulating a Qwen3-VL 4B browser-use model for a Visual Agent course demo.\n"
            "Return ONLY JSON matching the provided output schema. Do not write Markdown.\n"
            "The user task may be Chinese or English. Use the attached screenshot and the JSON input.\n"
            "Output exactly ONE next computer_use action for the current screenshot.\n"
            "Do not output a full plan. Do not assume hidden page coordinates or task-specific shortcuts.\n"
            "Use only the current screenshot, the user task, the current page metadata, and the previous action history.\n"
            "Use normalized coordinates in 0..1000 for left_click.\n"
            "If the task is complete based on the current screenshot and history, return terminate with status success.\n"
            "If the task cannot be completed or you are stuck, return terminate with status failure.\n"
            "For unused action argument fields, use null. Use keys [\"Enter\"] exactly.\n\n"
            f"MODEL_INPUT_JSON:\n{json.dumps(model_input, ensure_ascii=False, indent=2)}"
        )


STEP_MODEL = CodexStepModel(timeout_seconds=90)


class BrowserSession:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.playwright: Any | None = None
        self.browser: Any | None = None
        self.context: Any | None = None
        self.page: Any | None = None
        self.executor: ActionExecutor | None = None
        self.history: list[dict[str, Any]] = []
        self.last_action: dict[str, Any] | None = None
        self.last_thought = "等待开始。"
        self.status = "idle"
        self.paused = True
        self.mock_index = 0
        self.agent_max_steps = AGENT_MAX_STEPS
        self.agent_task = ""
        self.model_provider = "none"
        self.model_input: dict[str, Any] | None = None
        self.model_output: dict[str, Any] | None = None
        self.updated_at = time.time()

    def ensure_started(self) -> None:
        with self.lock:
            if self.page is not None:
                return
            self.playwright = sync_playwright().start()
            executable_path = find_edge()
            launch_options: dict[str, Any] = {"headless": True}
            if executable_path:
                launch_options["executable_path"] = executable_path
            self.browser = self.playwright.chromium.launch(**launch_options)
            self._new_context(DEFAULT_URL)

    def reset(self, url: str = DEFAULT_URL) -> dict[str, Any]:
        with self.lock:
            self.ensure_started()
            self._new_context(url)
            self.history.clear()
            self.last_action = None
            self.last_thought = "已重置浏览器会话。"
            self.status = "ready"
            self.paused = True
            self.mock_index = 0
            self.agent_max_steps = AGENT_MAX_STEPS
            self.agent_task = ""
            self.model_provider = "none"
            self.model_input = None
            self.model_output = None
            self.updated_at = time.time()
            return self.state()

    def _new_context(self, url: str) -> None:
        if self.context is not None:
            try:
                self.context.close()
            except PlaywrightError:
                pass
        assert self.browser is not None
        self.context = self.browser.new_context(viewport={"width": VIEWPORT[0], "height": VIEWPORT[1]})
        self.page = self.context.new_page()
        self.page.route("https://cdnjs.cloudflare.com/**", lambda route: route.abort())
        self.executor = ActionExecutor(self.page, image_size=VIEWPORT)
        self.page.goto(url)
        self.page.wait_for_load_state("domcontentloaded")

    def screenshot(self) -> bytes:
        with self.lock:
            self.ensure_started()
            assert self.page is not None
            return self.page.screenshot(type="png")

    def execute(self, tool_call: dict[str, Any], thought: str | None = None, coordinate_space: str = "normalized") -> dict[str, Any]:
        with self.lock:
            self.ensure_started()
            assert self.page is not None
            assert self.executor is not None
            arguments = tool_call["arguments"]
            action = arguments.get("action")

            if action == "left_click" and coordinate_space == "pixel":
                x, y = arguments["coordinate"]
                self.page.mouse.click(float(x), float(y))
                executed = True
                error = None
            elif action == "terminate":
                executed = True
                error = None
                self.status = arguments.get("status", "terminated")
                self.paused = True
            else:
                result = self.executor.execute({"name": tool_call.get("name", "computer_use"), "arguments": arguments})
                executed = result.executed
                error = result.error
                if result.terminated:
                    self.status = result.terminate_status or "terminated"
                    self.paused = True

            if action != "terminate":
                try:
                    self.page.wait_for_load_state("domcontentloaded", timeout=1500)
                except PlaywrightError:
                    pass
                self.status = "ready" if executed else "error"

            action_record = {
                "action": action,
                "arguments": arguments,
                "coordinate_space": coordinate_space,
                "executed": executed,
                "error": error,
            }
            if action == "left_click" and coordinate_space == "normalized":
                action_record["pixel"] = list(normalized_to_pixel(arguments["coordinate"], VIEWPORT))
            self.last_action = action_record
            self.last_thought = thought or self.last_thought
            self.history.append(action_record)
            self.updated_at = time.time()
            return self.state()

    def manual_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        action = payload["action"]
        if action == "left_click":
            tool_call = {"name": "computer_use", "arguments": {"action": "left_click", "coordinate": payload["coordinate"]}}
            return self.execute(tool_call, "人工接管：点击当前浏览器画面。", coordinate_space="pixel")
        if action == "type":
            tool_call = {"name": "computer_use", "arguments": {"action": "type", "text": payload["text"]}}
            return self.execute(tool_call, "人工接管：输入文本。")
        if action == "key":
            keys = payload.get("keys") or [payload.get("key", "Enter")]
            tool_call = {"name": "computer_use", "arguments": {"action": "key", "keys": keys}}
            return self.execute(tool_call, "人工接管：按键。")
        if action == "scroll":
            tool_call = {"name": "computer_use", "arguments": {"action": "scroll", "pixels": payload.get("pixels", 500)}}
            return self.execute(tool_call, "人工接管：滚动页面。")
        raise ValueError(f"unsupported manual action {action!r}")

    def mock_next(self) -> dict[str, Any]:
        with self.lock:
            if self.mock_index >= len(MOCK_STEPS):
                self.paused = True
                return self.state()
            item = MOCK_STEPS[self.mock_index]
            self.mock_index += 1
            return self.execute(item["tool"], item["thought"], coordinate_space="normalized")

    def start_agent(self, task: str) -> dict[str, Any]:
        with self.lock:
            self.reset()
            self.agent_task = task
            RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
            self.mock_index = 0
            self.agent_max_steps = AGENT_MAX_STEPS
            self.model_provider = STEP_MODEL.provider
            self.model_input = None
            self.model_output = None
            self.last_thought = "任务已接收。下一步会截图当前页面，并让模型只输出一个动作。"
            self.status = "ready"
            self.paused = False
            self.updated_at = time.time()
            return self.state()

    def agent_next(self) -> dict[str, Any]:
        with self.lock:
            if not self.agent_task:
                self.last_thought = "还没有收到用户任务。"
                self.status = "error"
                self.paused = True
                return self.state()
            if self.mock_index >= self.agent_max_steps:
                self.last_thought = "达到最大步数，任务仍未完成。"
                self.status = "failure"
                self.paused = True
                return self.state()

            self.ensure_started()
            assert self.page is not None
            RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
            screenshot_path = RUNTIME_DIR / f"agent_step_{self.mock_index:03d}.png"
            self.page.screenshot(path=str(screenshot_path))
            prediction = STEP_MODEL.predict_next(self.agent_task, self.state(), screenshot_path)
            self.model_provider = prediction.get("provider", STEP_MODEL.provider)
            self.model_input = prediction.get("model_input")
            self.model_output = {k: v for k, v in prediction.items() if k not in {"model_input"}}
            tool_call = prediction.get("tool_call")
            if not isinstance(tool_call, dict):
                self.last_thought = "模型输出动作格式无效。"
                self.status = "error"
                self.paused = True
                return self.state()
            self.mock_index += 1
            return self.execute(tool_call, prediction.get("thought"), coordinate_space="normalized")

    def set_paused(self, paused: bool) -> dict[str, Any]:
        with self.lock:
            self.paused = paused
            self.status = "paused" if paused else "ready"
            self.updated_at = time.time()
            return self.state()

    def state(self) -> dict[str, Any]:
        url = ""
        title = ""
        cart_badge: str | None = None
        cart_storage: str | None = None
        product_title: str | None = None
        if self.page is not None:
            try:
                url = self.page.url
                title = self.page.title()
            except PlaywrightError:
                pass
            try:
                badge = self.page.locator("#cartBadge")
                if badge.count() > 0:
                    cart_badge = badge.first.inner_text(timeout=200).strip()
            except PlaywrightError:
                pass
            try:
                cart_storage = self.page.evaluate("localStorage.getItem('ecommerce_cart')")
            except PlaywrightError:
                pass
            try:
                heading = self.page.locator(".info-section h1")
                if heading.count() > 0:
                    product_title = heading.first.inner_text(timeout=200).strip()
            except PlaywrightError:
                pass
        return {
            "status": self.status,
            "paused": self.paused,
            "url": url,
            "title": title,
            "cartBadge": cart_badge,
            "cartStorage": cart_storage,
            "productTitle": product_title,
            "viewport": {"width": VIEWPORT[0], "height": VIEWPORT[1]},
            "mockIndex": self.mock_index,
            "mockTotal": self.agent_max_steps if self.agent_task else len(MOCK_STEPS),
            "agentTask": self.agent_task,
            "modelProvider": self.model_provider,
            "modelInput": self.model_input,
            "modelOutput": self.model_output,
            "lastThought": self.last_thought,
            "lastAction": self.last_action,
            "history": self.history[-30:],
            "updatedAt": self.updated_at,
        }

    def close(self) -> None:
        with self.lock:
            for resource in (self.context, self.browser):
                if resource is not None:
                    try:
                        resource.close()
                    except PlaywrightError:
                        pass
            if self.playwright is not None:
                try:
                    self.playwright.stop()
                except PlaywrightError:
                    pass
            self.playwright = None
            self.browser = None
            self.context = None
            self.page = None
            self.executor = None


SESSION = BrowserSession()
atexit.register(SESSION.close)


class LiveBrowserHandler(BaseHTTPRequestHandler):
    server_version = "LiveBrowserHTTP/0.1"

    def do_OPTIONS(self) -> None:
        self._send_empty(204)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        try:
            if path == "/api/state":
                SESSION.ensure_started()
                self._send_json(SESSION.state())
            elif path == "/api/screenshot":
                image = SESSION.screenshot()
                self._send_bytes(image, "image/png")
            else:
                self._send_json({"error": "not found"}, 404)
        except Exception as exc:  # noqa: BLE001 - HTTP layer must return JSON errors
            self._send_json({"error": str(exc)}, 500)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            payload = self._read_json()
            if path == "/api/session/start":
                state = SESSION.reset(payload.get("url", DEFAULT_URL))
            elif path == "/api/session/reset":
                state = SESSION.reset(payload.get("url", DEFAULT_URL))
            elif path == "/api/session/pause":
                state = SESSION.set_paused(True)
            elif path == "/api/session/resume":
                state = SESSION.set_paused(False)
            elif path == "/api/action":
                state = SESSION.execute(
                    payload["tool"],
                    payload.get("thought"),
                    payload.get("coordinateSpace", "normalized"),
                )
            elif path == "/api/manual":
                state = SESSION.manual_action(payload)
            elif path == "/api/mock/next":
                state = SESSION.mock_next()
            elif path == "/api/agent/start":
                task = payload.get("task")
                if not isinstance(task, str) or not task.strip():
                    raise ValueError("agent start requires non-empty task")
                state = SESSION.start_agent(task.strip())
            elif path == "/api/agent/next":
                state = SESSION.agent_next()
            else:
                self._send_json({"error": "not found"}, 404)
                return
            self._send_json(state)
        except Exception as exc:  # noqa: BLE001
            self._send_json({"error": str(exc)}, 500)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _send_empty(self, status: int) -> None:
        self.send_response(status)
        self._cors_headers()
        self.end_headers()

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, payload: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self._cors_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def log_message(self, format: str, *args: Any) -> None:
        return


def main() -> None:
    server = HTTPServer((HOST, PORT), LiveBrowserHandler)
    print(f"live browser server: http://{HOST}:{PORT}")
    print(f"default url: {DEFAULT_URL}")
    server.serve_forever()


if __name__ == "__main__":
    main()
