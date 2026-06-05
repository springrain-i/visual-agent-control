<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { actionLabels, defaultTask } from "./data/mockTrajectory";

const API_BASE = "http://127.0.0.1:8765/api";
const taskText = ref(defaultTask);
const screenRef = ref(null);
const isComposerCollapsed = ref(false);
const state = ref({
  status: "未连接",
  paused: true,
  url: "",
  title: "",
  cartBadge: null,
  cartStorage: null,
  productTitle: null,
  viewport: { width: 1280, height: 720 },
  mockIndex: 0,
  mockTotal: 8,
  modelProvider: "none",
  lastThought: "输入任务后，我会打开网页并实时执行动作。",
  lastAction: null,
  history: [],
});
const screenshotSrc = ref("");
const isConnected = ref(false);
const isAutoRunning = ref(false);
const isBusy = ref(false);
let pollTimer = null;
let autoTimer = null;
let scrollTimer = null;

const stepThoughts = [
  "等待用户输入任务。拿到提示词后，我会先观察当前页面，再输出可执行的浏览器动作。",
  "页面已经回到 TestWeb 工作台，需要先找到与用户任务匹配的入口。",
  "观察到电商商城入口，任务要求搜索并加购商品，因此进入商城模块。",
  "商城页面顶部有搜索框，下一步先聚焦输入区域。",
  "搜索框处于可输入状态，写入任务中的商品关键词。",
  "关键词已经输入，需要提交搜索并等待结果页更新。",
  "结果页出现匹配商品，进入商品详情页确认目标。",
  "详情页中可见加入购物车按钮，点击完成加购动作。",
  "购物车数量发生变化，任务可以结束。",
];

const statusLabel = computed(() => {
  if (isBusy.value && isComposerCollapsed.value) {
    return "处理中";
  }
  if (!isConnected.value) {
    return "等待后端";
  }
  if (isAutoRunning.value) {
    return "执行中";
  }
  if (state.value.status === "success") {
    return "完成";
  }
  if (state.value.status === "ready" && state.value.mockIndex === 0) {
    return "就绪";
  }
  return state.value.paused ? "已暂停" : "就绪";
});

const progressWidth = computed(() => {
  const total = Math.max(state.value.mockTotal || 1, 1);
  return `${Math.min((state.value.mockIndex / total) * 100, 100)}%`;
});

const actionText = computed(() => {
  const action = state.value.lastAction?.action;
  return actionLabels[action] || action || "等待";
});

const clickPoint = computed(() => {
  const action = state.value.lastAction;
  if (!action || action.action !== "left_click") {
    return null;
  }
  if (action.pixel) {
    return action.pixel;
  }
  if (action.coordinate_space === "pixel" && action.arguments?.coordinate) {
    return action.arguments.coordinate;
  }
  return null;
});

const markerStyle = computed(() => {
  if (!clickPoint.value) {
    return {};
  }
  const [x, y] = clickPoint.value;
  return {
    left: `${(Number(x) / state.value.viewport.width) * 100}%`,
    top: `${(Number(y) / state.value.viewport.height) * 100}%`,
  };
});

const evidenceText = computed(() => {
  if (state.value.cartBadge === "1") {
    return `购物车 ${state.value.cartBadge}，${state.value.productTitle || "商品"} 已加入`;
  }
  if (state.value.productTitle) {
    return state.value.productTitle;
  }
  return state.value.title || "浏览器会话";
});

const thoughtText = computed(() => state.value.lastThought || stepThoughts[state.value.mockIndex]);

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `HTTP ${response.status}`);
  }
  return response.json();
}

async function refreshState() {
  try {
    state.value = await request("/state");
    isConnected.value = true;
    screenshotSrc.value = `${API_BASE}/screenshot?t=${Date.now()}`;
  } catch {
    isConnected.value = false;
  }
}

async function resetSession() {
  stopAuto();
  isBusy.value = true;
  try {
    state.value = await request("/session/reset", {
      method: "POST",
      body: JSON.stringify({}),
    });
    isConnected.value = true;
    screenshotSrc.value = `${API_BASE}/screenshot?t=${Date.now()}`;
  } finally {
    isBusy.value = false;
  }
}

async function runAgentStep() {
  if (!isConnected.value || isBusy.value) {
    return;
  }
  isBusy.value = true;
  try {
    state.value = await request("/agent/next", {
      method: "POST",
      body: JSON.stringify({ task: taskText.value.trim() || defaultTask }),
    });
    screenshotSrc.value = `${API_BASE}/screenshot?t=${Date.now()}`;
  } finally {
    isBusy.value = false;
  }
}

async function submitTask() {
  stopAuto();
  isComposerCollapsed.value = true;
  isBusy.value = true;
  try {
    state.value = await request("/agent/start", {
      method: "POST",
      body: JSON.stringify({ task: taskText.value.trim() || defaultTask }),
    });
    isConnected.value = true;
    screenshotSrc.value = `${API_BASE}/screenshot?t=${Date.now()}`;
  } finally {
    isBusy.value = false;
  }
  startAuto();
}

function startAuto() {
  if (!isConnected.value || isAutoRunning.value) {
    return;
  }
  isAutoRunning.value = true;
  autoTimer = window.setInterval(async () => {
    if (isBusy.value) {
      return;
    }
    if (state.value.mockIndex >= state.value.mockTotal) {
      stopAuto();
      return;
    }
    await runAgentStep();
  }, 1300);
}

async function pauseAuto() {
  stopAuto();
  if (isConnected.value) {
    state.value = await request("/session/pause", {
      method: "POST",
      body: JSON.stringify({}),
    });
  }
}

async function restartDemo() {
  stopAuto();
  isComposerCollapsed.value = false;
  taskText.value = defaultTask;
  await resetSession();
}

function stopAuto() {
  if (autoTimer !== null) {
    window.clearInterval(autoTimer);
    autoTimer = null;
  }
  isAutoRunning.value = false;
}

async function sendManualClick(event) {
  const element = screenRef.value;
  if (!element || !isConnected.value || isBusy.value) {
    return;
  }
  stopAuto();
  const rect = element.getBoundingClientRect();
  const x = ((event.clientX - rect.left) / rect.width) * state.value.viewport.width;
  const y = ((event.clientY - rect.top) / rect.height) * state.value.viewport.height;
  isBusy.value = true;
  try {
    state.value = await request("/manual", {
      method: "POST",
      body: JSON.stringify({ action: "left_click", coordinate: [Math.round(x), Math.round(y)] }),
    });
    screenshotSrc.value = `${API_BASE}/screenshot?t=${Date.now()}`;
  } finally {
    isBusy.value = false;
  }
}

async function sendManualScroll(event) {
  if (!isConnected.value || isBusy.value) {
    return;
  }
  event.preventDefault();
  stopAuto();
  if (scrollTimer !== null) {
    window.clearTimeout(scrollTimer);
  }
  scrollTimer = window.setTimeout(async () => {
    isBusy.value = true;
    try {
      state.value = await request("/manual", {
        method: "POST",
        body: JSON.stringify({ action: "scroll", pixels: Math.round(event.deltaY || 0) }),
      });
      screenshotSrc.value = `${API_BASE}/screenshot?t=${Date.now()}`;
    } finally {
      isBusy.value = false;
    }
  }, 60);
}

function submitOnEnter(event) {
  if (event.shiftKey) {
    return;
  }
  event.preventDefault();
  submitTask();
}

onMounted(() => {
  refreshState();
  pollTimer = window.setInterval(refreshState, 650);
});

onBeforeUnmount(() => {
  stopAuto();
  if (pollTimer !== null) {
    window.clearInterval(pollTimer);
  }
  if (scrollTimer !== null) {
    window.clearTimeout(scrollTimer);
  }
});
</script>

<template>
  <main class="app-shell">
    <section class="browser-canvas">
      <div class="browser-frame">
        <div class="browser-bar">
          <div class="dots">
            <span class="dot" />
            <span class="dot" />
            <span class="dot" />
          </div>
          <div class="url">{{ state.url || "Playwright browser session" }}</div>
          <span class="state-pill">{{ statusLabel }}</span>
        </div>

        <div class="viewport" @wheel="sendManualScroll">
          <img
            v-if="screenshotSrc"
            ref="screenRef"
            class="live-screen"
            :src="screenshotSrc"
            alt="Playwright 实时浏览器画面"
            @click="sendManualClick"
          />
          <div v-else class="empty-screen">
            <b>等待浏览器会话</b>
            <span>输入任务后会打开网页并开始执行。</span>
          </div>

          <div class="action-card">
            <div class="action-row">
              <span>第 {{ state.mockIndex }} 步</span>
              <b>{{ actionText }}</b>
            </div>
            <p>{{ thoughtText }}</p>
            <small>{{ evidenceText }}</small>
          </div>

          <div v-if="clickPoint" class="click-marker" :style="markerStyle">
            <span />
          </div>
        </div>
      </div>

      <div
        v-if="isComposerCollapsed"
        class="collapsed-composer"
        title="展开输入框"
        @click="isComposerCollapsed = false"
      >
        <span>{{ statusLabel }} · {{ state.modelProvider || "model" }}</span>
        <b>{{ state.mockIndex }}/{{ state.mockTotal }}</b>
        <button type="button" title="重新开始" :disabled="isBusy" @click.stop="restartDemo">重启</button>
      </div>

      <div v-else class="floating-composer">
        <textarea
          v-model="taskText"
          rows="1"
          placeholder="在 final 本地随时向 Codex 提问"
          @keydown.enter="submitOnEnter"
        />
        <div class="composer-tools">
          <button class="icon-button" type="button" title="重新开始" :disabled="isBusy" @click="restartDemo">↺</button>
          <button class="mini-chip" type="button" title="模型版本">5.5</button>
          <button class="icon-button muted" type="button" title="暂停" :disabled="!isConnected" @click="pauseAuto">
            {{ isAutoRunning ? "Ⅱ" : "…" }}
          </button>
          <button class="send-button" type="button" :disabled="isBusy" title="执行任务" @click="submitTask">↑</button>
        </div>
        <div class="composer-progress"><span :style="{ width: progressWidth }" /></div>
      </div>
    </section>
  </main>
</template>
