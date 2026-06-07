# Visual Agent Control

本仓库是课程项目里 `sqx` 侧负责的 Visual Agent 执行脚手架。它负责把“用户自然语言任务”转成一轮一轮的浏览器操作流程：

```text
用户输入任务
-> 后端截图当前页面
-> 调用视觉模型输出下一步动作
-> Playwright 执行动作
-> 再截图、再调用模型
-> 直到成功、失败或达到最大步数
```

当前版本已经可以本地演示完整闭环。模型侧还没有真实 4B/Qwen 接口时，后端临时使用 Codex CLI 模拟“视觉模型每一步输出一个动作”。等训练和部署完成后，只需要把这部分 provider 替换成真实 `model_predict`。

## 当前状态

- 已实现真实浏览器执行环境：使用 Playwright 控制本地网页。
- 已实现一轮一轮的闭环推理：不是一次性生成完整路线，而是每一步重新看截图再决策。
- 已实现 Vue 演示 UI：用户输入任务，页面中间显示真实网页，左上角显示模型思考和动作。
- 已实现人工接管：演示 UI 可以暂停，用户可以点击真实网页画面或滚动页面。
- 已实现模型输出解析和动作执行：支持点击、输入、回车、滚动、等待、终止。
- 当前 provider 是 `codex-exec`，只用于在 4B 模型接口完成前做脚手架联调。

## 目录说明

```text
D:\Code\NLP\final
├── live_browser_server.py                 # 主后端：浏览器、截图、模型调用、动作执行、API
├── agent-console-vue/                     # Vue 前端演示界面
├── visual_agent/                          # 可复用的 agent loop、parser、executor、model client
├── web_tasks/TestWeb/                     # CJH 提供的本地测试网页
├── tests/                                 # 单元测试
├── visual_agent_model_interface.md        # 模型输入输出接口详细说明
├── visual_agent_model_output.schema.json  # 单步动作输出 JSON Schema
└── .gitignore                             # 忽略运行日志、截图、node_modules、本地工具等
```

## 本地运行

### 1. 准备环境

需要：

- Python 3.10+
- Node.js / npm
- Microsoft Edge
- Python Playwright

如果是第一次运行，可以先安装依赖：

```powershell
pip install playwright pytest
cd agent-console-vue
npm install
```

说明：当前脚手架使用系统里的 Microsoft Edge，不强制下载 Playwright 自带 Chromium。

### 2. 启动后端

在仓库根目录执行：

```powershell
python live_browser_server.py
```

默认后端地址：

```text
http://127.0.0.1:8765
```

### 3. 启动前端

新开一个终端：

```powershell
cd agent-console-vue
npm run dev -- --port 5174
```

打开：

```text
http://127.0.0.1:5174
```

## 演示任务示例

可以在前端输入：

```text
Open the shop, search for USB, open the product detail page, and add the product to the cart.
```

当前演示会打开 `web_tasks/TestWeb/` 里的本地商城页面，然后按“截图 -> 模型输出动作 -> Playwright 执行”的方式逐步完成任务。

## 后端 API

前端主要使用这些接口：

| 接口 | 方法 | 作用 |
| --- | --- | --- |
| `/api/state` | GET | 获取当前页面、agent 状态、步骤、最新动作 |
| `/api/screenshot` | GET | 获取当前浏览器截图 |
| `/api/session/reset` | POST | 重置浏览器会话 |
| `/api/agent/start` | POST | 设置用户任务，并初始化 agent 状态 |
| `/api/agent/next` | POST | 执行一次“截图 -> 调模型 -> 动作执行” |
| `/api/manual` | POST | 人工接管时执行点击、滚动等动作 |

### `/api/agent/start`

请求：

```json
{
  "task": "Open the shop, search for USB, open the product detail page, and add the product to the cart."
}
```

说明：

- 这里只保存用户任务和初始化状态。
- 不会一次性生成完整动作序列。
- 真正的模型调用发生在后续每一次 `/api/agent/next`。

### `/api/agent/next`

请求体可以为空：

```json
{}
```

每调用一次，后端只执行一步：

```text
当前页面截图
-> 构造模型输入
-> 模型输出一个 computer_use 动作
-> Playwright 执行动作
-> 返回最新状态
```

## 模型侧接入重点

模型侧只需要提供一个“看图 + 任务 + 历史 -> 下一步动作”的接口。推荐形式：

```python
def model_predict(
    image_path: str,
    task: str,
    history: list[dict],
    prompt: str,
) -> str:
    ...
```

也可以先提供 HTTP 接口，只要后端能把它包装成上面的函数即可。

### 模型输入

每一步模型应看到：

```json
{
  "task": "用户输入的自然语言任务",
  "screenshot_path": "runtime/visual_agent/agent_step_003.png",
  "page": {
    "url": "当前页面 URL",
    "title": "当前页面标题",
    "viewport": {
      "width": 1280,
      "height": 720
    }
  },
  "history": [
    {
      "action": "left_click",
      "arguments": {
        "coordinate": [523, 58]
      },
      "executed": true
    }
  ]
}
```

注意：

- 正式推理时，模型不能拿到隐藏的页面坐标。
- 正式推理时，模型不能拿到人工写死的任务路线。
- 模型应该只根据当前截图、用户任务和历史动作决定下一步。

### 模型输出

模型每次只能输出一个动作。推荐输出格式：

```xml
<think>
The current screenshot shows the shop page. I should click the search box first.
</think>

<tool_call>
{"name":"computer_use","arguments":{"action":"left_click","coordinate":[523,58]}}
</tool_call>
```

如果直接返回 JSON，也要满足 `visual_agent_model_output.schema.json`：

```json
{
  "thought": "The search box is visible, so I should click it.",
  "tool_call": {
    "name": "computer_use",
    "arguments": {
      "action": "left_click",
      "coordinate": [523, 58]
    }
  }
}
```

坐标使用 0 到 1000 的归一化截图坐标：

```text
[0, 0]       表示截图左上角
[1000,1000] 表示截图右下角
```

### 支持动作

| action | 参数 | 含义 |
| --- | --- | --- |
| `open_url` | `url` | 打开指定网页 |
| `left_click` | `coordinate: [x, y]` | 点击截图坐标 |
| `type` | `text` | 输入文本 |
| `key` | `keys` | 按键，例如 `["Enter"]` |
| `scroll` | `pixels` | 上下滚动，正数向下，负数向上 |
| `wait` | `time` | 等待若干秒 |
| `terminate` | `status: success/failure` | 结束任务 |

任务完成时输出：

```xml
<think>
The cart badge shows the product has been added, so the task is complete.
</think>

<tool_call>
{"name":"computer_use","arguments":{"action":"terminate","status":"success"}}
</tool_call>
```

## 如何替换成真实 4B 模型

当前真实浏览器后端的临时 provider 在 `live_browser_server.py`：

```text
CodexStepModel.predict_next(...)
```

正式接入时建议做法：

1. 保留浏览器、截图、API、前端 UI 不变。
2. 新增一个 4B/Qwen provider，例如 `QwenStepModel`。
3. 在 `predict_next(task, state, screenshot_path)` 内调用训练侧部署好的模型服务。
4. 把模型输出解析成一个 `tool_call`。
5. 返回给现有 Playwright 执行器。

如果模型侧先给的是 Python 函数，可以参考 `visual_agent/model_clients.py` 里的 `FunctionModelClient`。

如果模型侧给的是 HTTP 服务，建议接口形态类似：

```http
POST /model_predict
Content-Type: multipart/form-data

image=<当前截图>
task=<用户任务>
history=<历史动作 JSON>
prompt=<动作格式提示词>
```

返回：

```json
{
  "text": "<think>...</think><tool_call>{...}</tool_call>"
}
```

## 给模型侧同学的最小接入清单

需要确认并提供：

1. 推理阶段图片如何传入：本地路径、base64、multipart file 还是别的方式。
2. 推理阶段文本 prompt 如何传入：只传用户任务，还是需要额外系统提示词。
3. 模型输出是否能稳定包含一个 `<tool_call>`。
4. 点击坐标是否使用 0 到 1000 的归一化坐标。
5. 单步推理平均耗时和最长超时时间。
6. 模型服务部署地址、端口和启动命令。

只要这些信息明确，脚手架侧就可以把当前 `codex-exec` provider 替换成真实模型 provider。

## 验证命令

后端和核心模块测试：

```powershell
python -m pytest -q
```

前端构建：

```powershell
cd agent-console-vue
npm run build
```

## 协作注意事项

- 不要提交 `node_modules/`。
- 不要提交 `runtime/`、`trajectory_logs/`、临时截图、录屏和日志。
- 不要提交 `tools/codex.exe`。
- 不要提交飞书、GitHub、模型服务等本地 token 或认证文件。
- 如果新增模型服务配置，优先使用环境变量，并在 README 里写清楚变量名。

更详细的模型输入输出规范见 `visual_agent_model_interface.md`。
