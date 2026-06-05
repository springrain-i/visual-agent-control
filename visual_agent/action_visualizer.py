from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .executor import normalized_to_pixel


@dataclass(frozen=True)
class ActionVisualization:
    """Page overlay metadata recorded for demo review."""

    step_id: int
    action: str
    detail: str
    thought: str
    pixel: list[int] | None = None


class ActionVisualizer:
    """Render model thoughts and browser actions inside a Playwright page."""

    def __init__(
        self,
        page: Any,
        image_size: tuple[int, int] = (1280, 720),
        pause_ms: int = 700,
    ) -> None:
        self.page = page
        self.image_size = image_size
        self.pause_ms = pause_ms

    def show_action(self, tool_call: dict[str, Any], thought: str | None, step_id: int) -> ActionVisualization | None:
        if not hasattr(self.page, "evaluate"):
            return None

        arguments = tool_call.get("arguments", {})
        action = str(arguments.get("action", "unknown"))
        detail = self._format_detail(action, arguments)
        pixel = self._pixel_for_action(action, arguments)
        visualization = ActionVisualization(
            step_id=step_id,
            action=action,
            detail=detail,
            thought=(thought or "").strip(),
            pixel=list(pixel) if pixel else None,
        )

        payload = {
            "stepId": visualization.step_id,
            "action": visualization.action,
            "detail": visualization.detail,
            "thought": visualization.thought,
            "pixel": visualization.pixel,
        }
        self.page.evaluate(_OVERLAY_SCRIPT, payload)
        return visualization

    def pause(self) -> None:
        if hasattr(self.page, "wait_for_timeout"):
            self.page.wait_for_timeout(self.pause_ms)

    def clear(self) -> None:
        if hasattr(self.page, "evaluate"):
            self.page.evaluate(
                """() => {
                    const root = document.getElementById("visual-agent-overlay");
                    if (root) root.remove();
                }"""
            )

    def _pixel_for_action(self, action: str, arguments: dict[str, Any]) -> tuple[int, int] | None:
        if action != "left_click":
            return None
        coordinate = arguments.get("coordinate")
        if not isinstance(coordinate, list) or len(coordinate) != 2:
            return None
        return normalized_to_pixel(coordinate, self.image_size)

    def _format_detail(self, action: str, arguments: dict[str, Any]) -> str:
        if action == "left_click":
            return f"click {arguments.get('coordinate')}"
        if action == "open_url":
            return f"open {arguments.get('url')}"
        if action == "type":
            return f'type "{arguments.get("text", "")}"'
        if action == "key":
            return "press " + "+".join(str(key) for key in arguments.get("keys", []))
        if action == "scroll":
            return f"scroll {arguments.get('pixels')} px"
        if action == "wait":
            return f"wait {arguments.get('time')} s"
        if action == "terminate":
            return f"terminate: {arguments.get('status')}"
        return action


_OVERLAY_SCRIPT = """(payload) => {
  const existing = document.getElementById("visual-agent-overlay");
  if (existing) existing.remove();

  const root = document.createElement("div");
  root.id = "visual-agent-overlay";
  root.setAttribute("aria-hidden", "true");
  root.style.position = "fixed";
  root.style.inset = "0";
  root.style.zIndex = "2147483647";
  root.style.pointerEvents = "none";
  root.style.fontFamily = "'Segoe UI', 'Microsoft YaHei UI', sans-serif";
  root.style.color = "#f7fff9";

  const style = document.createElement("style");
  style.textContent = `
    @keyframes vaPulse {
      0% { transform: translate(-50%, -50%) scale(.58); opacity: .95; }
      70% { transform: translate(-50%, -50%) scale(1.35); opacity: .18; }
      100% { transform: translate(-50%, -50%) scale(1.58); opacity: 0; }
    }
    @keyframes vaPanel {
      from { transform: translateY(-12px); opacity: 0; }
      to { transform: translateY(0); opacity: 1; }
    }
    @keyframes vaToast {
      0% { transform: translate(-50%, 8px); opacity: 0; }
      18%, 82% { transform: translate(-50%, 0); opacity: 1; }
      100% { transform: translate(-50%, -8px); opacity: .75; }
    }
    .va-panel {
      position: fixed;
      left: 22px;
      top: 70px;
      z-index: 2147483647;
      width: min(580px, calc(100vw - 44px));
      border: 1px solid rgba(125, 231, 204, .48);
      border-radius: 14px;
      background: linear-gradient(135deg, #071f1d, #10342e);
      box-shadow: 0 20px 54px rgba(0, 0, 0, .38), inset 0 1px 0 rgba(255, 255, 255, .12);
      padding: 14px 16px 15px;
      animation: vaPanel .22s ease-out;
    }
    .va-topline {
      display: flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 8px;
      font-size: 13px;
      letter-spacing: .01em;
    }
    .va-step {
      display: inline-flex;
      align-items: center;
      height: 24px;
      padding: 0 9px;
      border-radius: 999px;
      background: #8bf2ce;
      color: #062622;
      font-weight: 800;
    }
    .va-action {
      display: inline-flex;
      align-items: center;
      height: 24px;
      padding: 0 10px;
      border-radius: 999px;
      background: rgba(255, 211, 119, .16);
      border: 1px solid rgba(255, 211, 119, .44);
      color: #ffe7ad;
      font-weight: 800;
    }
    .va-detail {
      overflow: hidden;
      color: #d7f7ec;
      font-weight: 700;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .va-thought-label {
      margin-bottom: 3px;
      color: #8bf2ce;
      font-size: 12px;
      font-weight: 800;
      text-transform: uppercase;
    }
    .va-thought {
      display: -webkit-box;
      overflow: hidden;
      color: #f4fffb;
      font-size: 15px;
      line-height: 1.44;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
    }
    .va-marker {
      position: fixed;
      z-index: 2147483647;
      width: 96px;
      height: 96px;
      border-radius: 999px;
      transform: translate(-50%, -50%);
    }
    .va-ring, .va-ring2 {
      position: absolute;
      inset: 0;
      border: 5px solid #ffcf5a;
      border-radius: 999px;
      box-shadow: 0 0 26px rgba(255, 207, 90, .72);
      animation: vaPulse .82s ease-out infinite;
    }
    .va-ring2 {
      border-color: #4ef0d0;
      animation-delay: .18s;
    }
    .va-dot {
      position: absolute;
      left: 50%;
      top: 50%;
      width: 18px;
      height: 18px;
      border: 3px solid #07211d;
      border-radius: 999px;
      background: #ffcf5a;
      box-shadow: 0 0 0 6px rgba(255, 207, 90, .22);
      transform: translate(-50%, -50%);
    }
    .va-click-label {
      position: absolute;
      left: 50%;
      top: calc(100% + 8px);
      padding: 4px 8px;
      border-radius: 999px;
      background: rgba(7, 33, 29, .94);
      border: 1px solid rgba(255, 207, 90, .62);
      color: #ffecaa;
      font-size: 12px;
      font-weight: 900;
      transform: translateX(-50%);
      white-space: nowrap;
    }
    .va-toast {
      position: fixed;
      z-index: 2147483647;
      left: 50%;
      bottom: 34px;
      max-width: min(620px, calc(100vw - 44px));
      padding: 12px 16px;
      border-radius: 999px;
      background: rgba(13, 39, 37, .96);
      border: 1px solid rgba(139, 242, 206, .44);
      box-shadow: 0 14px 40px rgba(0, 0, 0, .28);
      color: #f8fff9;
      font-size: 15px;
      font-weight: 800;
      text-align: center;
      animation: vaToast .7s ease-out both;
    }
  `;

  const panel = document.createElement("div");
  panel.className = "va-panel";
  panel.innerHTML = `
    <div class="va-topline">
      <span class="va-step">STEP ${payload.stepId}</span>
      <span class="va-action">${escapeHtml(payload.action)}</span>
      <span class="va-detail">${escapeHtml(payload.detail || "")}</span>
    </div>
    <div class="va-thought-label">model think</div>
    <div class="va-thought">${escapeHtml(payload.thought || "No explicit thought returned.")}</div>
  `;
  root.appendChild(style);
  root.appendChild(panel);

  if (payload.pixel) {
    const marker = document.createElement("div");
    marker.className = "va-marker";
    marker.style.left = `${payload.pixel[0]}px`;
    marker.style.top = `${payload.pixel[1]}px`;
    marker.innerHTML = `
      <span class="va-ring"></span>
      <span class="va-ring2"></span>
      <span class="va-dot"></span>
      <span class="va-click-label">CLICK</span>
    `;
    root.appendChild(marker);
  } else {
    const toast = document.createElement("div");
    toast.className = "va-toast";
    toast.textContent = payload.detail || payload.action;
    root.appendChild(toast);
  }

  (document.body || document.documentElement).appendChild(root);

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }
}"""
