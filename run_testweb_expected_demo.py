from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from visual_agent.action_visualizer import ActionVisualizer
from visual_agent.agent_loop import AgentLoop, AgentTask
from visual_agent.executor import ActionExecutor
from visual_agent.model_clients import MockModelClient


VIEWPORT = (1280, 720)
VISUAL_PAUSE_MS = 1500


def find_edge() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    raise FileNotFoundError("Microsoft Edge executable not found")


def tool(action: str, thought: str, **arguments: Any) -> dict[str, Any]:
    payload = {"action": action, **arguments}
    return {
        "thought": thought,
        "target": {
            "name": "computer_use",
            "arguments": payload,
        },
    }


def cart_contains_one_item(page: Any, task: AgentTask, history: list[dict[str, Any]]) -> tuple[bool, str | None]:
    if not history or history[-1].get("action") != "terminate":
        return False, "task state may be complete, waiting for model terminate"
    try:
        badge = page.locator("#cartBadge").inner_text(timeout=1000).strip()
        url = page.url
    except Exception as exc:  # noqa: BLE001
        return False, f"checker_error: {exc}"
    if badge == "1" and "product.html?id=4" in url:
        return True, None
    return False, f"expected cart badge 1 on product id 4, got badge={badge!r}, url={url}"


def main() -> None:
    workbench_url = Path("web_tasks/TestWeb/index.html").resolve().as_uri()
    actions = [
        tool(
            "open_url",
            "The browser is blank, so I should open the TestWeb workbench first.",
            url=workbench_url,
        ),
        tool(
            "left_click",
            "The workbench shows the ecommerce shop card. I should enter the shop module.",
            coordinate=[246, 580],
        ),
        tool(
            "left_click",
            "The shop homepage is open and the search box is visible in the navbar. I should focus it.",
            coordinate=[561, 42],
        ),
        tool(
            "type",
            "The search input is focused. I should type the product keyword USB.",
            text="USB",
        ),
        tool(
            "key",
            "The keyword has been entered. I should press Enter to submit the search.",
            keys=["Enter"],
        ),
        tool(
            "left_click",
            "The search result page shows one matching product. I should click the view details button.",
            coordinate=[157, 703],
        ),
        tool(
            "left_click",
            "The USB-C charger detail page is open. I should click Add to Cart.",
            coordinate=[722, 736],
        ),
        tool(
            "terminate",
            "The cart badge shows one item, so the task is complete.",
            status="success",
        ),
    ]

    task = AgentTask(
        task_id="testweb_shop_usb_add_cart",
        instruction="Open the shop, search for USB, open the product detail page, and add the product to the cart.",
        start_url=None,
        max_steps=10,
        image_size=VIEWPORT,
    )

    run_dir = Path("trajectory_logs") / task.task_id
    video_dir = run_dir / "video"
    stable_video_path = video_dir / "testweb_shop_usb_add_cart_visual_slow.webm"
    video_dir.mkdir(parents=True, exist_ok=True)
    video_path: str | None = None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=find_edge())
        context = browser.new_context(
            viewport={"width": VIEWPORT[0], "height": VIEWPORT[1]},
            record_video_dir=str(video_dir),
            record_video_size={"width": VIEWPORT[0], "height": VIEWPORT[1]},
        )
        page = context.new_page()
        page.route("https://cdnjs.cloudflare.com/**", lambda route: route.abort())
        model = MockModelClient(actions)
        executor = ActionExecutor(page, image_size=task.image_size)
        visualizer = ActionVisualizer(page, image_size=task.image_size, pause_ms=VISUAL_PAUSE_MS)
        loop = AgentLoop(
            model=model,
            executor=executor,
            run_dir=run_dir,
            success_checker=cart_contains_one_item,
            visualizer=visualizer,
        )
        result = loop.run(task)
        final_url = page.url
        cart_badge = page.locator("#cartBadge").inner_text(timeout=1000).strip()
        context.close()
        if page.video:
            video_path = page.video.path()
            shutil.copyfile(video_path, stable_video_path)
            video_path = str(stable_video_path)
        browser.close()

    print(f"success={result.success}")
    print(f"failure_reason={result.failure_reason}")
    print(f"final_url={final_url}")
    print(f"cart_badge={cart_badge}")
    print(f"log_path={result.log_path}")
    print(f"video_path={video_path}")


if __name__ == "__main__":
    main()
