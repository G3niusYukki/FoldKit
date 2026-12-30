/* FoldKit front-end — no build step, no external dependencies. */
"use strict";

const state = {
  data: null,
  page: "overview",
  filter: "all",
  jobActive: null,
  lastJob: null,
  pollingJobId: null,
  jobTimer: null,
  dockHidden: false,
  fetching: false,
  screenTimer: null,
  modalType: null,
  connResult: null,
  pendingScroll: null,
  stopped: false,
};

const PAGE_LABELS = {
  overview: "总览",
  fonts: "字体工坊",
  device: "连接与部署",
  guide: "应用指南",
  explore: "玩机地图",
};

const ICONS = {
  check: '<path d="m5 12 4 4L19 6"/>',
  alert: '<path d="M10.3 3.6 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.6a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
  arrow: '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
  arrowRight: '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
  external: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  play: '<path d="m7 4 13 8-13 8Z"/>',
  zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9Z"/>',
  wifi: '<path d="M5 12.5a10 10 0 0 1 14 0"/><path d="M8.5 16a5 5 0 0 1 7 0"/><path d="M2 9a15 15 0 0 1 20 0"/><circle cx="12" cy="20" r=".7"/>',
  wifiOff: '<path d="M5 12.5a10 10 0 0 1 2.7-1.8"/><path d="M12 9a10 10 0 0 1 7 3.5"/><path d="M8.5 16a5 5 0 0 1 7 0"/><path d="m2 2 20 20"/>',
  lock: '<rect x="4" y="10" width="16" height="11" rx="3"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
  phone: '<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M10 18.5h4"/>',
  monitor: '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8"/><path d="M12 17v4"/>',
  x: '<path d="m6 6 12 12"/><path d="m18 6-12 12"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.8-4L3 9"/><path d="M3 4v5h5"/><path d="M4 13a8 8 0 0 0 14.8 4L21 15"/><path d="M21 20v-5h-5"/>',
  layers: '<path d="m12 2 9 5-9 5-9-5Z"/><path d="m3 12 9 5 9-5"/><path d="m3 17 9 5 9-5"/>',
  feather: '<path d="M20.2 12.2a6 6 0 0 0-8.4-8.5L5 10.5V19h8.5Z"/><path d="M16 8 2 22"/><path d="M17.5 15H9"/>',
  compass: '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  dot: '<circle cx="12" cy="12" r="2.5"/>',
  sliders: '<path d="M4 21v-7"/><path d="M4 10V3"/><path d="M12 21v-9"/><path d="M12 8V3"/><path d="M20 21v-5"/><path d="M20 12V3"/><path d="M1 14h6"/><path d="M9 8h6"/><path d="M17 16h6"/>',
  terminal: '<path d="m5 7 5 5-5 5"/><path d="M12 17h7"/>',
};

const FILTERS = [
  { id: "all", label: "全部", match: () => true },
  { id: "free", label: "免费开源", match: (f) => f.tags.includes("免费开源") },
  { id: "variable", label: "可变字重", match: (f) => f.tags.includes("可变字重") },
  { id: "styled", label: "适合尝鲜", match: (f) => f.tags.includes("风格化") },
];

const PROJECTS = [
  {
    kind: "LSPosed · 内屏优化",
    name: "FoldNav",
    status: "lhasa 适配",
    tone: "green",
    desc: "为内屏单独接管旋转与导航体验：隐藏手势条留白、压缩内屏状态栏、让内外屏切换更跟手。作用范围仅 SystemUI，是 18 Fold 上最有针对性的一款。",
    tags: ["需要 Root / LSPosed", "可选 KernelSU"],
    url: "https://github.com/Lcmagi/FoldNav",
    warning: "不要改 cutout 显示配置，否则可能导致开机卡住或触控异常。",
  },
  {
    kind: "LSPosed · 多任务",
    name: "HyperPlus",
    status: "Alpha · 谨慎尝鲜",
    tone: "amber",
    desc: "围绕折叠屏做的一整套增强：面朝方向旋转、半自动旋转、按应用设置旋转策略、折叠分屏、最多 8 个分屏应用和可选全局 DPI。",
    tags: ["需要 Root / LSPosed", "Alpha 0.10.0"],
    url: "https://github.com/213DEE/HyperPlus",
    warning: "项目仍是 Alpha，存在 SystemUI 崩溃可能；作者带了崩溃熔断，但尝鲜前请备份。",
  },
  {
    kind: "LSPosed · 画幅解锁",
    name: "18FoldAspectUnlock",
    status: "当前固件不匹配",
    tone: "red",
    desc: "把更多应用加入内屏「画幅切换」白名单，同时加入紧凑外屏状态栏、半透明状态栏和内屏分屏栏等细节优化。",
    tags: ["需要 LSPosed", "固件版本限定"],
    url: "https://github.com/ymy615/18FoldAspectUnlock",
    warning: "只适配 OS4.0.21.0 / 4.0.22.0 / 4.0.26.0.XPNCNXM；你的 Beta 版本不在支持列表，暂不建议使用。",
  },
  {
    kind: "LSPosed · 系统定制",
    name: "HyperGO",
    status: "需自行验证",
    tone: "amber",
    desc: "面向 HyperOS 4 的通用系统定制模块：双行/合并状态栏、超级岛、手势与单手操作、AI 键、Flyme 风格小功能，以及系统应用清理等。",
    tags: ["需要 Root / LSPosed", "非 lhasa 专属"],
    url: "https://github.com/EggFine/HyperGO",
    warning: "功能多且覆盖面广，部分选项可能影响稳定性；当前 Beta 固件上的兼容性没有现成结论。",
  },
  {
    kind: "隐私 · 广告过滤",
    name: "HyperPrivacy",
    status: "有 Shizuku 轻量模式",
    tone: "green",
    desc: "为系统应用与第三方 SDK 屏蔽广告、追踪和联网权限，内置百余条规则。免 Root 时仅能通过 Shizuku 对少量系统遥测应用断网；完整能力需要 Root + LSPosed。",
    tags: ["Root + LSPosed", "免 Root 有限可用"],
    url: "https://github.com/ZSflee/hyper-privacy",
    warning: "断网可能影响应用通知或账号功能，建议先明白每条规则再开启。",
  },
  {
    kind: "字体 · 开源打包",
    name: "hyperos-font-mtz",
    status: "FoldKit 的字体来源",
    tone: "lime",
    desc: "把多款 OFL 开源字体打包成澎湃主题可用的 MTZ，包含霞鹜文楷、Noto Sans SC、思源宋体、得意黑、站酷快乐体等。FoldKit 已把其中的 TTF 抽出来，走 OpenDIYFont 免 Root 注入。",
    tags: ["免 Root", "OFL 开源字体"],
    url: "https://github.com/zhangswings/hyperos-font-mtz",
    warning: "仓库在 Redmi K100 / HyperOS 4.0 上验证过；新机型可能遇到主题商店校验或下载错误，MTZ 导入方式仍可作备选。",
  },
];

/* ---------- tiny utilities ---------- */
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[character]));
}

function icon(name, size = 17) {
  return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ICONS.dot}</svg>`;
}

function formatBytes(bytes) {
  const size = Number(bytes) || 0;
  if (!size) return "—";
  if (size >= 1_000_000) return `${(size / 1_000_000).toFixed(1)} MB`;
  return `${Math.round(size / 1000)} KB`;
}

function formatNumber(number) {
  return new Intl.NumberFormat("en-US").format(Number(number) || 0);
}

function isJobActive() {
  return Boolean(state.jobActive && ["queued", "running"].includes(state.jobActive.status));
}

function busyAttr() {
  return isJobActive() ? "disabled" : "";
}

function toast(message, tone = "good") {
  const root = $("#toast-root");
  if (!root) return;
  const node = document.createElement("div");
  node.className = `toast ${tone}`;
  node.innerHTML = `${icon(tone === "bad" ? "alert" : "check", 15)}<span>${esc(message)}</span>`;
  root.appendChild(node);
  window.setTimeout(() => {
    node.style.opacity = "0";
    node.style.transform = "translateX(8px)";
    node.style.transition = "opacity 180ms ease, transform 180ms ease";
    window.setTimeout(() => node.remove(), 220);
  }, tone === "bad" ? 4800 : 3200);
}

/* ---------- API ---------- */
async function apiRequest(path, options = {}) {
  let response;
  try {
    response = await fetch(path, { cache: "no-store", ...options });
  } catch (error) {
    throw new Error("无法连接 FoldKit 本地服务。请确认 FoldKit 仍在运行，然后刷新页面。");
  }
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json().catch(() => null) : null;
  if (!response.ok || !payload || payload.ok === false) {
    throw new Error((payload && payload.error) || `请求失败（HTTP ${response.status}）`);
  }
  return payload;
}

async function apiPost(path, body = {}) {
  return apiRequest(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

/* ---------- overview refresh ---------- */
async function refreshOverview(notify = false, spinButton = false) {
  if (state.fetching || state.stopped) return;
  state.fetching = true;
  const refreshButton = $("#refresh-btn");
  if (spinButton && refreshButton) refreshButton.classList.add("spinning");
  try {
    const payload = await apiRequest("/api/overview");
    state.data = payload;
    if (!state.lastJob && payload.jobs && payload.jobs.length) {
      state.lastJob = payload.jobs[0];
    }
    updateChrome();
    const editing = document.activeElement && ["INPUT", "TEXTAREA"].includes(document.activeElement.tagName);
    const pairOpen = state.page === "device" && $("#pair-details") && $("#pair-details").open;
    if (!editing && !pairOpen) renderPage();
    const active = (payload.jobs || []).find((job) => ["queued", "running"].includes(job.status));
    if (active && (!state.jobActive || state.jobActive.id !== active.id) && state.pollingJobId !== active.id) {
      adoptJob(active);
    }
  } catch (error) {
    if (!state.data) renderFatal(error.message);
    if (notify) toast(error.message, "bad");
  } finally {
    state.fetching = false;
    if (refreshButton) window.setTimeout(() => refreshButton.classList.remove("spinning"), 200);
  }
}

function updateChrome() {
  const data = state.data;
  if (!data) return;
  const device = data.device || {};
  const connected = Boolean(device.connected);
  const status = $("#top-status");
  const statusText = $("#top-status-text");
  const sidebarDevice = $("#sidebar-device");
  if (status && statusText) {
    status.classList.toggle("online", connected);
    status.classList.toggle("offline", !connected);
    statusText.textContent = connected ? "手机已连接" : "手机未连接";
  }
  if (sidebarDevice) {
    sidebarDevice.textContent = connected ? `${device.name || "Android"} · ${device.os_version || ""}`.trim() : "等待手机连接";
  }
  const count = $("#nav-font-count");
  if (count) count.textContent = String((data.fonts || []).filter((font) => font.ready).length);
  $$(".nav-item").forEach((item) => item.classList.toggle("active", item.dataset.page === state.page));
  const label = $("#page-label");
  if (label) label.textContent = PAGE_LABELS[state.page] || "";
  document.title = `${PAGE_LABELS[state.page] || "总览"} · FoldKit`;
}

/* ---------- rendering pages ---------- */
function renderPage() {
  if (!state.data) return;
  const view = $("#view");
  if (!view) return;
  const renderers = {
    overview: renderOverview,
    fonts: renderFonts,
    device: renderDevice,
    guide: renderGuide,
    explore: renderExplore,
  };
  const html = (renderers[state.page] || renderOverview)();
  view.innerHTML = html;
  renderTaskDock();
  if (state.pendingScroll) {
    const target = document.getElementById(state.pendingScroll);
    state.pendingScroll = null;
    if (target) window.setTimeout(() => target.scrollIntoView({ behavior: "smooth", block: "center" }), 80);
  }
}

function renderFatal(message) {
  const view = $("#view");
  if (!view) return;
  view.innerHTML = `
    <div class="panel empty-state">
      <h2 class="section-title" style="margin-bottom:8px">FoldKit 暂时没有响应</h2>
      <p style="color:var(--muted);font-size:13px;max-width:520px;margin:0 auto 16px">${esc(message)}</p>
      <button class="btn primary" type="button" data-action="manual-refresh">${icon("refresh", 16)} 重试</button>
    </div>`;
}

function renderOverview() {
  const data = state.data;
  const device = data.device || {};
  const connected = Boolean(device.connected);
  const shizuku = device.shizuku || {};
  const opendiy = device.opendiy || {};
  const fonts = data.fonts || [];
  const readyFonts = fonts.filter((font) => font.ready).length;
  const busy = isJobActive();
  const busyText = busy ? "任务进行中…" : "";
  const battery = device.battery || {};
  const storage = device.storage || {};
  const batteryValue = connected && battery.level !== undefined ? `${battery.level}%` : "—";
  const batterySub = connected
    ? battery.temperature_c !== undefined ? `${battery.temperature_c}°C · ${battery.status_label || ""}` : (battery.status_label || "")
    : "未连接";
  const osValue = connected ? (device.hyperos || "Android") : "—";
  const osSub = connected ? `Android ${device.android || "?"}` : "等待连接";
  const storageValue = connected && storage.available_gb !== undefined ? `${storage.available_gb} GB` : "—";
  const storageSub = connected && storage.total_gb !== undefined ? `共 ${storage.total_gb} GB · 已用 ${storage.used_percent ?? "?"}%` : "剩余空间";

  const check = (kind, title, detail, action = "") => {
    const markIcon = kind === "ok" ? icon("check", 14) : kind === "warn" ? icon("alert", 14) : icon("dot", 14);
    return `
      <div class="check-row">
        <span class="check-mark ${kind === "ok" ? "" : kind === "warn" ? "warn" : "off"}">${markIcon}</span>
        <div class="check-copy"><strong>${esc(title)}</strong><small>${esc(detail)}</small></div>
        ${action}
      </div>`;
  };

  const shizukuRow = !shizuku.installed
    ? check("off", "Shizuku Next 尚未安装", "需要适配 Android 17 的 Shizuku 分支", connected ? `<button class="btn ghost small" type="button" data-action="prepare" ${busy ? "disabled" : ""}>准备</button>` : "")
    : shizuku.running
      ? check("ok", "Shizuku 引擎正在运行", `${shizuku.version || "已安装"} · 后台服务就绪`)
      : check("warn", "Shizuku 已安装，待启动", `${shizuku.version || "已安装"} · 点右侧即可启动`, `<button class="btn lime small" type="button" data-action="start-shizuku" ${busy ? "disabled" : ""}>启动</button>`);

  const opendiyRow = opendiy.installed
    ? check("ok", "OpenDIYFont 已就绪", `v${opendiy.version || "?"} · 手机上已安装`, `<button class="btn ghost small" type="button" data-launch-app="opendiy">打开</button>`)
    : check("warn", "OpenDIYFont 尚未安装", "字体导入器还没到手机上", connected ? `<button class="btn ghost small" type="button" data-action="prepare" ${busy ? "disabled" : ""}>准备</button>` : "");

  const fontRow = readyFonts === fonts.length && fonts.length > 0
    ? check("ok", `${readyFonts} / ${fonts.length} 款本地字体已备好`, "含 1 款苹方可变字体 · 随时可发送")
    : check("warn", `${readyFonts} / ${fonts.length} 款字体可用`, "有字体文件尚未就绪", `<button class="btn ghost small" type="button" data-nav="fonts">查看</button>`);

  const heroPrimary = connected
    ? `<button class="btn primary" type="button" data-action="prepare" ${busy ? "disabled" : ""}>${icon("zap", 16)}${busy ? esc(busyText) : "一键准备"}</button>`
    : `<button class="btn primary" type="button" data-nav="device">${icon("wifi", 16)} 连接手机</button>`;

  const activityJob = state.jobActive || state.lastJob || (data.jobs && data.jobs[0]);
  let activityHtml;
  if (activityJob) {
    const statusLabel = activityJob.status === "running" ? "进行中" : activityJob.status === "queued" ? "排队中" : activityJob.status === "success" ? "已完成" : "未完成";
    const pillClass = activityJob.status === "success" ? "green" : activityJob.status === "error" ? "red" : "amber";
    const lines = (activityJob.logs || []).slice(-7);
    const logHtml = lines.length
      ? lines.map((line) => `<div class="log-line ${esc(line.level || "info")}"><span class="log-at">${esc(line.at || "")}</span><span class="log-text">${esc(line.text || "")}</span></div>`).join("")
      : '<div class="terminal-empty">准备中，等待第一条日志…</div>';
    activityHtml = `
      <div class="activity-head">
        <div class="activity-title">${icon("terminal", 15)}<span>最近任务 · ${esc(activityJob.title || "FoldKit")}</span></div>
        <span class="pill ${pillClass}">${statusLabel}</span>
      </div>
      ${["queued", "running"].includes(activityJob.status) ? `
        <div class="job-status-line"><div class="progress"><i style="width:${Math.max(3, activityJob.progress || 0)}%"></i></div><span>${esc(activityJob.message || "")}</span></div>` : ""}
      <div class="terminal">${logHtml}</div>`;
  } else {
    activityHtml = `
      <div class="activity-head">
        <div class="activity-title">${icon("terminal", 15)}<span>活动记录</span></div>
        <span class="pill">等待第一项任务</span>
      </div>
      <div class="terminal">
        <div class="terminal-empty">$ foldkit — 一切准备就绪</div>
        <div class="terminal-empty">提示：先确认手机已解锁，再点击「一键准备」或前往字体工坊。</div>
      </div>`;
  }

  return `
    <section class="hero">
      <div class="hero-copy">
        <span class="eyebrow">Xiaomi 18 Fold · Local Toolbox</span>
        <h1>折叠的是屏幕，<br><em>不是体验。</em></h1>
        <p>一个只跑在你这台 Mac 上的小工坊。部署环境、启动 Shizuku、把喜欢的字体送到手机——不用记命令，也无需猜下一步。</p>
        <div class="hero-actions">
          ${heroPrimary}
          <button class="btn ghost" type="button" data-nav="fonts">${icon("feather", 16)} 逛逛字体工坊</button>
        </div>
        <div class="hero-note">6 款内置字体 · 全程本机运行 · 不向云端上传任何数据</div>
      </div>
      <div class="hero-art" aria-hidden="true">
        <div class="fold-device">
          <div class="fold-screen">
            <div class="fold-status">
              <span>08:36</span>
              <span class="signal">5G&nbsp; ▮▮▮▮ &nbsp;${connected ? `${battery.level ?? 0}%` : "100%"}</span>
            </div>
            <div class="fold-center">
              <small>FoldKit · Open the space</small>
              <h2>自在<span>开合</span></h2>
            </div>
            <div class="fold-bottom">
              <b>FoldKit for</b>
              <span>Xiaomi 18 Fold</span>
            </div>
          </div>
        </div>
        <span class="fold-chip fold-chip-a">${icon("feather", 13)} 换一款喜欢的字体</span>
        <span class="fold-chip fold-chip-b">${icon("shield", 13)} 随时恢复系统默认</span>
      </div>
    </section>

    <div class="dashboard-grid">
      <section class="panel device-card">
        <div class="device-card-top">
          <div class="device-title">
            <span class="device-badge">F</span>
            <div>
              <h2>${connected ? esc(device.name || "Android 设备") : "还没有连接手机"}</h2>
              <p>${connected ? `${esc((device.codename || "").toUpperCase())} · ${esc(device.model)}` : "准备好后，状态会显示在这里"}</p>
            </div>
          </div>
          <span class="pill ${connected ? "green" : "red"}">${connected ? "已连接" : "未连接"}</span>
        </div>

        ${connected ? `
          <div class="device-metrics">
            <div class="metric">
              <span>电池</span>
              <strong>${esc(batteryValue)}</strong>
              <div style="color:var(--faint);font-size:9.5px;margin-top:2px">${esc(batterySub)}</div>
            </div>
            <div class="metric">
              <span>系统</span>
              <strong>${esc(osValue)}</strong>
              <div style="color:var(--faint);font-size:9.5px;margin-top:2px">${esc(osSub)}</div>
            </div>
            <div class="metric">
              <span>可用存储</span>
              <strong>${esc(storageValue)}</strong>
              <div class="storage-track"><i style="width:${Math.min(100, Math.max(0, Number(storage.used_percent) || 0))}%"></i></div>
              <div style="color:var(--faint);font-size:9.5px;margin-top:5px">${esc(storageSub)}</div>
            </div>
          </div>` : `
          <div class="device-metrics">
            <div class="metric"><span>连接方式</span><strong>无线调试</strong></div>
            <div class="metric"><span>目标系统</span><strong>HyperOS 4</strong></div>
            <div class="metric"><span>推荐字体</span><strong>苹方 UI SC</strong></div>
          </div>`}

        <div class="checklist">
          ${check(connected ? "ok" : "warn", connected ? `已通过${device.transport || "ADB"}连接` : "等待无线调试连接", connected ? `${device.serial || ""}` : (device.error || "在“连接与部署”里扫描或输入配对码"), connected ? "" : `<button class="btn ghost small" type="button" data-nav="device">去连接</button>`)}
          ${connected ? shizukuRow : check("off", "Shizuku Next 尚未连接", "连接手机后可一键部署")}
          ${connected ? opendiyRow : check("off", "OpenDIYFont 尚未连接", "字体导入器需要手机在线")}
          ${fontRow}
        </div>
      </section>

      <div class="stack">
        <button class="quick-card" type="button" data-nav="fonts">
          <span class="quick-icon coral">Aa</span>
          <span class="quick-copy"><strong>字体工坊</strong><small>6 款本地字体，挑一款发送到手机</small></span>
          <span class="quick-arrow">${icon("arrowRight", 17)}</span>
        </button>
        <button class="quick-card" type="button" data-nav="guide" data-scroll="restore-card">
          <span class="quick-icon lime">↺</span>
          <span class="quick-copy"><strong>恢复默认字体</strong><small>随时切回系统字体，导入记录不会丢</small></span>
          <span class="quick-arrow">${icon("arrowRight", 17)}</span>
        </button>
        <button class="quick-card" type="button" data-nav="device">
          <span class="quick-icon violet">⌁</span>
          <span class="quick-copy"><strong>连接与部署</strong><small>无线调试、配对、组件状态都在这里</small></span>
          <span class="quick-arrow">${icon("arrowRight", 17)}</span>
        </button>
      </div>
    </div>

    <section class="panel activity-panel">${activityHtml}</section>
  `;
}

function fontCard(font) {
  const connected = Boolean(state.data.device && state.data.device.connected);
  const busy = isJobActive();
  const isVf = font.style.includes("VF");
  const badge = !font.ready ? (font.id === "pingfang" ? "可选字体" : "缺少文件") : isVf ? "VF 可变字体" : font.tier === "free" ? "OFL 开源" : "风格化";
  const statNote = font.note || "";
  const disabled = !connected || !font.ready || busy;
  return `
    <article class="font-card" style="--font-accent:${esc(font.accent)}">
      <div class="font-preview">
        <img src="${esc(font.preview_url)}" alt="${esc(font.name)} 字体预览：山海之间，自在开合" loading="lazy" width="1200" height="300">
        <span class="font-badge ${isVf ? "vf" : ""}">${badge}</span>
      </div>
      <div class="font-body">
        <div class="font-heading">
          <div>
            <h3>${esc(font.name)}</h3>
            <p>${esc(font.roman)} · ${esc(font.source)}</p>
          </div>
          <span class="license-chip">${esc(font.license)}</span>
        </div>
        <p class="font-desc">${esc(font.desc)}</p>
        <div class="font-stats">
          <div class="font-stat"><span>字重</span><strong title="${esc(font.weight)}">${esc(font.style)}</strong></div>
          <div class="font-stat"><span>字形</span><strong>${formatNumber(font.glyphs)}</strong></div>
          <div class="font-stat"><span>体积</span><strong>${formatBytes(font.file_size)}</strong></div>
          <div class="font-stat"><span>来源</span><strong title="${esc(font.source)}">${esc(font.source)}</strong></div>
        </div>
        <div class="tag-row">${(font.tags || []).map((tag) => `<span class="tag">${esc(tag)}</span>`).join("")}</div>
        <p class="font-note">${esc(statNote)}</p>
        <div class="font-footer">
          <div class="font-actions">
            <button class="btn primary small" type="button" data-send-font="${esc(font.id)}" ${disabled ? "disabled" : ""} title="${!connected ? "请先连接手机" : busy ? "已有任务进行中" : !font.ready ? "本地字体文件缺失" : "推送字体并打开 OpenDIYFont"}">${icon("send", 14)} 发送到手机</button>
            ${font.weight_values && font.weight_values.length && font.ready
              ? `<button class="btn ghost small" type="button" data-enable-weights="${esc(font.id)}" ${disabled ? "disabled" : ""} title="在 OpenDIYFont 导入并应用后点击：为可变字体声明字重，再重新应用">${icon("sliders", 14)} 启用多字重</button>`
              : ""}
            ${font.ready
              ? `<a class="btn ghost small" href="${esc(font.download_url)}" download>${icon("download", 14)} 下载 TTF</a>`
              : `<button class="btn ghost small" type="button" disabled title="可选字体不随仓库分发，请按 README 在本地准备">本地准备后启用</button>`}
          </div>
          <a href="${esc(font.license_url)}" target="_blank" rel="noopener" class="link-btn">许可</a>
        </div>
        <div class="font-secondary">
          <a href="${esc(font.source_url)}" target="_blank" rel="noopener">${esc(font.source)} 来源 ↗</a>
          ${font.mtz ? `<button class="link-btn" type="button" data-send-mtz="${esc(font.id)}" ${(!connected || busy) ? "disabled" : ""}>另存 MTZ 给 HyperTheme ↓</button>` : "<span>没有 MTZ 打包</span>"}
        </div>
      </div>
    </article>`;
}

function renderFonts() {
  const data = state.data;
  const fonts = data.fonts || [];
  const device = data.device || {};
  const connected = Boolean(device.connected);
  const opendiy = device.opendiy || {};
  const busy = isJobActive();
  const visible = fonts.filter((font) => (FILTERS.find((item) => item.id === state.filter) || FILTERS[0]).match(font));
  const filterButtons = FILTERS.map((filter) => `
    <button class="chip ${state.filter === filter.id ? "active" : ""}" type="button" data-filter="${filter.id}">
      ${esc(filter.label)} <b>${fonts.filter(filter.match).length}</b>
    </button>`).join("");

  let banner = "";
  if (!connected) {
    banner = `<div class="prereq-banner">${icon("wifiOff", 17)}<span>手机目前没有连接。先回到连接页，把无线调试接上再发送字体。</span><button class="btn ghost small" type="button" data-nav="device">去连接</button></div>`;
  } else if (!opendiy.installed) {
    banner = `<div class="prereq-banner">${icon("alert", 17)}<span>手机上还缺少 OpenDIYFont。点右侧“一键准备”，FoldKit 会顺便装好并启动 Shizuku。</span><button class="btn primary small" type="button" data-action="prepare" ${busy ? "disabled" : ""}>一键准备</button></div>`;
  } else if (device.shizuku && !device.shizuku.running) {
    banner = `<div class="prereq-banner">${icon("alert", 17)}<span>OpenDIYFont 已安装，但 Shizuku 后台服务没在运行；应用字体时会需要它。</span><button class="btn primary small" type="button" data-action="start-shizuku" ${busy ? "disabled" : ""}>启动 Shizuku</button></div>`;
  }

  return `
    <div class="page-head">
      <div>
        <span class="eyebrow">Font Atelier</span>
        <h1>字体工坊</h1>
        <p>六款字体，六种气质。点击「发送到手机」后，FoldKit 会把 TTF 放进手机下载目录并打开 OpenDIYFont；可变字体导入后还可点「启用多字重」，解锁系统的「粗细」滑块。</p>
      </div>
      <div class="head-actions">
        <button class="btn ghost small" type="button" data-nav="guide">${icon("phone", 15)} 查看应用步骤</button>
      </div>
    </div>
    ${banner}
    <div class="filter-row">
      <div class="filter-chips">${filterButtons}</div>
      <span style="color:var(--faint);font-size:10.5px">${visible.length} / ${fonts.length} 款字体 · 仅发送，不自动应用</span>
    </div>
    <div class="fonts-grid">
      ${visible.map(fontCard).join("") || `<div class="empty-state">这个分类里暂时没有字体。</div>`}
    </div>
  `;
}

function renderDevice() {
  const data = state.data;
  const device = data.device || {};
  const connected = Boolean(device.connected);
  const busy = isJobActive();
  const apps = Object.fromEntries((data.apps || []).map((app) => [app.id, app]));
  const services = {
    shizuku: device.shizuku || {},
    opendiy: device.opendiy || {},
    themetool: device.themetool || {},
  };
  const connResult = state.connResult
    ? `<div class="service-result ${state.connResult.bad ? "bad" : ""}">${esc(state.connResult.text)}</div>`
    : "";

  const deviceOptions = (device.devices || []).length > 1
    ? `<div class="device-list">
        ${(device.devices || []).filter((item) => item.state === "device").map((item) => `
          <button class="device-option ${item.serial === device.serial ? "active" : ""}" type="button" data-select-device="${esc(item.serial)}">
            ${icon("wifi", 12)} ${esc(item.serial)} ${item.serial === device.serial ? "<span>当前</span>" : ""}
          </button>`).join("")}
      </div>`
    : "";

  const componentRow = (app, info, actions, detail) => {
    const installed = Boolean(info.installed);
    const status = info.running ? `<span class="pill green">运行中</span>` : installed ? `<span class="pill amber">已安装</span>` : `<span class="pill">未安装</span>`;
    return `
      <div class="component">
        <span class="component-icon ${installed ? "ready" : ""}">${icon(app ? "layers" : "phone", 18)}</span>
        <div class="component-main">
          <div class="component-title"><strong>${esc(app ? app.name : "Themetool")}</strong>${status}</div>
          <p>${esc(detail || (app ? app.note : ""))}</p>
          <div class="component-actions">${actions}</div>
        </div>
      </div>`;
  };

  const shizukuApp = apps.shizuku;
  const shizukuActions = [
    !services.shizuku.installed
      ? `<button class="btn primary small" type="button" data-action="prepare" ${(busy || !connected) ? "disabled" : ""}>${icon("download", 14)} 安装并准备</button>`
      : "",
    services.shizuku.installed && !services.shizuku.running
      ? `<button class="btn lime small" type="button" data-action="start-shizuku" ${busy ? "disabled" : ""}>${icon("play", 13)} 启动服务</button>`
      : "",
    services.shizuku.installed
      ? `<button class="btn ghost small" type="button" data-launch-app="shizuku">${icon("external", 13)} 打开 Shizuku</button>`
      : "",
  ].join("");

  const opendiyActions = [
    !services.opendiy.installed
      ? `<button class="btn primary small" type="button" data-action="prepare" ${(busy || !connected) ? "disabled" : ""}>${icon("download", 14)} 安装并准备</button>`
      : `<button class="btn lime small" type="button" data-launch-app="opendiy">${icon("external", 13)} 打开 OpenDIYFont</button>`,
    services.opendiy.installed
      ? `<button class="btn ghost small" type="button" data-nav="guide">${icon("phone", 13)} 怎么用？</button>`
      : "",
  ].join("");

  const themetoolInstalled = Boolean(services.themetool.installed);
  const themetoolActions = `<span style="color:var(--faint);font-size:10.5px">${themetoolInstalled ? `版本 ${esc(services.themetool.version || "未知")} · FoldKit 未捆绑，仅在检测到时显示` : "这是第三方闭源工具，FoldKit 不捆绑安装；可用 MTZ 备选路径手动导入。"}</span>`;

  return `
    <div class="page-head">
      <div>
        <span class="eyebrow">Connect &amp; Deploy</span>
        <h1>连接与部署</h1>
        <p>FoldKit 只做你明确点的动作。手机保持解锁、和 Mac 在同一个 Wi‑Fi，然后用无线调试连上即可。</p>
      </div>
      <div class="head-actions">
        <button class="btn ghost small" type="button" data-action="manual-refresh">${icon("refresh", 15)} 刷新状态</button>
      </div>
    </div>

    <div class="device-page-grid">
      <div class="stack">
        <section class="panel connection-card">
          <div class="connection-state ${connected ? "" : "off"}">
            <span class="connection-orb">${icon(connected ? "wifi" : "wifiOff", 22)}</span>
            <div>
              <h2>${connected ? `${esc(device.name || "Android")} 已连接` : "还没有发现手机"}</h2>
              <p>${connected ? esc(device.serial || "") : esc(device.error || "开启无线调试后，点击下方“扫描并重连”。")}</p>
            </div>
          </div>
          ${connected ? `
            <div class="info-grid">
              <div class="info-cell"><span>设备 / 代号</span><strong>${esc(device.model || "?")} / ${esc(device.codename || "?")}</strong></div>
              <div class="info-cell"><span>系统版本</span><strong title="${esc(device.os_version || "")}">${esc(device.os_version || "未知")}</strong></div>
              <div class="info-cell"><span>传输方式</span><strong>${esc(device.transport || "ADB")}</strong></div>
              <div class="info-cell"><span>Android / 架构</span><strong>${esc(device.android || "?")} (API ${esc(device.sdk || "?")}) · ${esc(device.abi || "")}</strong></div>
            </div>
            ${deviceOptions}` : ""}
          <div class="connection-actions">
            <button class="btn lime small" type="button" data-action="reconnect" ${busy ? "disabled" : ""}>${icon("wifi", 14)} 扫描并重连</button>
            <button class="btn ghost small" type="button" data-action="manual-refresh" ${busy ? "disabled" : ""}>${icon("refresh", 14)} 刷新</button>
          </div>
          ${connResult}
        </section>

        <details class="details-panel" id="pair-details">
          <summary>${icon("lock", 15)} 没连上？用无线调试配对码连接</summary>
          <form class="pair-form" id="pair-form">
            <div class="field"><label for="pair-host">手机 IP 地址</label><input id="pair-host" name="host" inputmode="tel" autocomplete="off" placeholder="例如 192.168.1.23"></div>
            <div class="field"><label for="pair-port">配对端口</label><input id="pair-port" name="port" inputmode="numeric" autocomplete="off" placeholder="6 位端口"></div>
            <div class="field"><label for="pair-code">6 位配对码</label><input id="pair-code" name="code" inputmode="numeric" autocomplete="one-time-code" placeholder="000000" maxlength="6"></div>
            <button class="btn primary small" type="submit" id="pair-submit" ${busy ? "disabled" : ""}>配对</button>
            <p class="pair-hint">在手机的「设置 → 更多设置 → 开发者选项 → 无线调试 → 使用配对码配对设备」里可以看到 IP、配对端口和配对码。端口每次重新配对都可能变化；配对成功后，FoldKit 会自动选对连接端口。</p>
          </form>
        </details>

        <section class="panel">
          <div class="panel-header">
            <div><h2>手机端组件</h2><p>两个组件都随 FoldKit 本地缓存，离线也能装。</p></div>
            <span class="pill lime">免 Root 路径</span>
          </div>
          <div class="component-list" style="padding:16px 18px 20px">
            ${componentRow(shizukuApp, services.shizuku, shizukuActions, `${shizukuApp ? shizukuApp.note : ""} 当前：${services.shizuku.installed ? services.shizuku.version : "未安装"}${services.shizuku.running ? " · 服务运行中" : ""}`)}
            ${componentRow(opendiyApp(services), services.opendiy, opendiyActions, `当前：${services.opendiy.installed ? `v${services.opendiy.version}` : "未安装"} · 字体文件由你在手机文件选择器中导入`)}
            ${componentRow(null, { ...services.themetool, installed: themetoolInstalled }, themetoolActions, "可选的第三方主题工具。它与 HyperTheme 不在本工具箱内整合；如遇主题校验问题，可把字体 MTZ 推送到手机后用这些工具手动导入。")}
          </div>
        </section>
      </div>

      <div class="stack">
        <section class="panel setup-card">
          <h3>第一次连接手机？</h3>
          <p>和电脑连同一个 Wi‑Fi，按顺序来：</p>
          <ol class="step-list">
            <li>在手机上打开 <strong>设置 → 更多设置 → 开发者选项 → 无线调试</strong>，打开总开关。</li>
            <li>保持无线调试页面打开（别让它退到后台）。Mac 会通过 mDNS 发现它，点 <strong>扫描并重连</strong>。</li>
            <li>如果扫描不到或提示未授权：点 <strong>使用配对码配对设备</strong>，把手机上的 IP、配对端口和 6 位码填进上方表单。</li>
            <li>连接成功后，手机保持解锁，点总览里的 <strong>一键准备</strong>。FoldKit 会安装并启动两个组件。</li>
          </ol>
          <div class="connection-actions" style="margin-top:15px">
            <button class="btn primary small" type="button" data-action="prepare" ${(!connected || busy) ? "disabled" : ""}>${icon("zap", 14)} 一键准备</button>
          </div>
        </section>

        <section class="panel setup-card">
          <h3>路径与本机环境</h3>
          <p>所有 adb 操作都从这台 Mac 发起，页面只监听本机回环地址。</p>
          <div class="info-grid" style="margin-bottom:0">
            <div class="info-cell"><span>ADB</span><strong title="${esc(data.adb && data.adb.path ? data.adb.path : "")}">${data.adb && data.adb.available ? "已找到" : "未找到"}</strong></div>
            <div class="info-cell"><span>服务地址</span><strong>127.0.0.1</strong></div>
            <div class="info-cell" style="grid-column:1/-1"><span>本机 adb 路径</span><strong title="${esc(data.adb && data.adb.path ? data.adb.path : "")}">${esc(data.adb && data.adb.path ? data.adb.path : "—")}</strong></div>
          </div>
        </section>

        <div class="safety-note">
          ${icon("shield", 16)}
          <div>手机上的“始终允许”是 Shizuku 的应用级授权；FoldKit 不会替你点同意，也不会自动修改系统设置。换字体前确认自己有备份，出现显示异常时用 OpenDIYFont 的“一键恢复系统默认字体”即可撤回。</div>
        </div>
      </div>
    </div>
  `;
}

function opendiyApp(services) {
  return {
    id: "opendiy",
    name: "OpenDIYFont",
    version: "1.4.10",
    component: "com.opendiyfont.app/.MainActivity",
    note: "源码可见的字体注入器。首次应用时会弹出 Shizuku 授权，之后由系统主题管理器完成应用。",
    url: "https://github.com/aonzey/OpenDIYFont",
  };
}

function renderGuide() {
  const device = state.data.device || {};
  const connected = Boolean(device.connected);
  const busy = isJobActive();
  return `
    <div class="page-head">
      <div>
        <span class="eyebrow">The Playbook</span>
        <h1>应用指南</h1>
        <p>把字体送进系统只需要手机上的四步。FoldKit 负责传输和打开工具；涉及 Shizuku 授权和系统“应用”按钮的地方，必须由你亲手点。</p>
      </div>
      <div class="head-actions">
        <button class="btn primary small" type="button" data-action="open-screen" ${connected ? "" : "disabled"}>${icon("monitor", 15)} 查看手机画面</button>
      </div>
    </div>

    <div class="guide-layout">
      <section class="panel guide-flow">
        <div class="guide-step">
          <span class="guide-num">1</span>
          <div class="guide-copy">
            <h3>在字体工坊选一款字体，点「发送到手机」</h3>
            <p>FoldKit 会通过无线 ADB 把 TTF 文件送到手机的<span class="inline-code">下载</span>目录，然后自动打开 OpenDIYFont。</p>
            <p class="hint">发送 ≠ 应用。这时手机字体完全不会改变；传输完成后会出现这份向导。</p>
          </div>
        </div>
        <div class="guide-step">
          <span class="guide-num">2</span>
          <div class="guide-copy">
            <h3>在 OpenDIYFont 里点「+ 导入字体」，选中刚送到的文件</h3>
            <p>在小米文件选择器里切到 <strong>浏览 → 下载</strong>。FoldKit 会把文件直接放进 Download 根目录；看不到时可以用文件选择器右上角的搜索功能输入字体文件名。勾选刚送达的字体，再点右下角 <kbd>确定</kbd>，回到应用后会看到「已导入 N 个字体」。</p>
            <p class="hint">任务日志里会显示完整文件名。文件选择器偶尔不显示刚推入的文件，等几秒或重新打开选择器即可；一次只导入一款更清楚。</p>
          </div>
        </div>
        <div class="guide-step">
          <span class="guide-num">3</span>
          <div class="guide-copy">
            <h3>点选刚导入的字体，按提示点「应用」</h3>
            <p>首次使用时，Shizuku 会弹出一个系统风格的授权页，标题大意为“要允许 OpenDIYFont 使用 Shizuku 吗？”。点 <strong>始终允许</strong>（只允许一次也可以），然后 OpenDIYFont 会跳到小米主题的字体详情页。</p>
            <p class="hint">如果这一步提示 Shizuku 不可用，回到「连接与部署」启动服务，确认手机保持解锁。</p>
          </div>
        </div>
        <div class="guide-step">
          <span class="guide-num">4</span>
          <div class="guide-copy">
            <h3>在主题详情页点底部蓝色的「应用」</h3>
            <p>这是小米主题管理器的最后一步。点下去后系统会应用字体；返回桌面，你会看到状态栏、设置和大部分应用的字形已经变化。</p>
            <p class="hint">回到 OpenDIYFont 首页时，如果按钮变成「一键恢复系统默认字体」，说明它已经记录到字体处于应用状态。</p>
            <p class="hint"><strong>可变字体（苹方、Noto Sans SC、思源宋体）：</strong>首次应用后回到 FoldKit，点字体卡片上的「启用多字重」。FoldKit 会补齐 OpenDIYFont 漏掉的字重声明并打开主题详情页，再点一次「应用」。之后在 设置 → 显示与亮度 → 字体样式和大小 里就能拖动「粗细」。静态字体没有这一步。</p>
          </div>
        </div>
      </section>

      <div class="guide-side">
        <section class="panel help-card" id="restore-card">
          <h3>${icon("refresh", 16)} 想换回默认字体？</h3>
          <p>OpenDIYFont 自带恢复入口。不需要刷机，也不用重新下载字体。</p>
          <ol class="restored-steps">
            <li>在手机上打开 <strong>OpenDIYFont</strong>；</li>
            <li>点 <strong>一键恢复系统默认字体</strong>；</li>
            <li>在确认框里再点 <strong>确认恢复默认字体</strong>。</li>
          </ol>
          <p style="margin-top:11px">主题注入方式恢复时一般无需重启。系统会短暂打开默认字体页面，属于正常现象；已导入的字体条目会保留，以后可以再次应用。</p>
          <div class="btn-row">
            <button class="btn primary small" type="button" data-launch-app="opendiy" ${connected ? "" : "disabled"}>${icon("phone", 14)} 打开 OpenDIYFont</button>
            <button class="btn ghost small" type="button" data-action="open-screen" ${connected ? "" : "disabled"}>${icon("monitor", 14)} 看手机画面</button>
          </div>
        </section>

        <section class="panel help-card warm">
          <h3>${icon("info", 16)} 可变字重，真的会变吗？</h3>
          <p>苹方这份 TTF 带 <strong>wght 100–900</strong> 和 <strong>wdth 80–120</strong> 两个可变轴。问题出在 OpenDIYFont 1.4.10：它写入的小米主题元数据把字重写成了空值，所以系统只使用默认 Medium，并提示「当前字体不支持粗细调节」。</p>
          <p><strong>FoldKit 的「启用多字重」会补上缺失的字重声明。</strong>苹方已在 HyperOS 4.0.100.3 真机验证：重新应用后，系统设置出现可用的「粗细」滑块，样张从细到粗会实际改变。FoldKit 按字体文件里的真实实例写入数值；Noto Sans SC 与思源宋体使用同一机制，但尚未真机验证。系统界面只提供粗细调节，未验证 wdth 宽度轴。</p>
        </section>

        <section class="panel help-card">
          <h3>${icon("shield", 16)} 许可与边界</h3>
          <p>五款 OFL 字体可自由使用，请保留相应许可。苹方字体来自 Apple 私有字体资源，仅供个人研究与测试，请不要把 TTF 再分发。</p>
          <p>主题注入依赖小米系统主题服务的内部行为。它能在这台 Beta 固件上工作，不代表以后的 OTA 一定会继续兼容。更新系统或出现显示异常时，先恢复默认字体。</p>
        </section>
      </div>
    </div>
  `;
}

function projectCard(project) {
  return `
    <article class="project-card">
      <div class="project-top">
        <span class="project-kind">${esc(project.kind)}</span>
        <span class="pill ${esc(project.tone)}">${esc(project.status)}</span>
      </div>
      <h3>${esc(project.name)}</h3>
      <p>${esc(project.desc)}</p>
      <div class="project-tags">${project.tags.map((tag) => `<span class="tag">${esc(tag)}</span>`).join("")}</div>
      <p style="flex:none;color:var(--faint);font-size:10.5px;line-height:1.7;margin:0">${esc(project.warning)}</p>
      <a class="project-link" href="${esc(project.url)}" target="_blank" rel="noopener">${icon("external", 13)} GitHub 项目</a>
    </article>`;
}

function renderExplore() {
  return `
    <div class="page-head">
      <div>
        <span class="eyebrow">The Modding Map</span>
        <h1>玩机地图</h1>
        <p>你的 18 Fold 还能怎么折腾？这里是一份按“与你的机型相关度”整理的项目索引。没被 FoldKit 内置的功能，都会明确写出 Root 要求与已知版本限制。</p>
      </div>
    </div>

    <div class="explore-hero">
      ${icon("compass", 25)}
      <div>
        <h2>FoldKit 选择走一条克制、免 Root 的路</h2>
        <p>内置能力只围绕「Shizuku Next + OpenDIYFont + 字体」。下面的 LSPosed 模块能改更多系统行为，但都需要 Root 或临时提权；请把兼容性和稳定性当作自己的责任，不要在主用机上盲刷。</p>
      </div>
    </div>

    <div class="project-grid">
      ${PROJECTS.map(projectCard).join("")}
    </div>

    <section class="beta-panel">
      <h2>${icon("info", 17)} 关于 Beta 与“偷渡”</h2>
      <p><strong>这台手机已经刷入内测：OS4.0.100.3.XPNCNXM。</strong> 所以不需要再为了体验 HyperOS 4 内测去走非官方路径。你原先遇到的是账号没有开发版权限；如果以后还想追下一期 Beta，从小米社区的「内测中心 → 我的内测」关注官方招募即可。</p>
      <p>网上流传的“偷渡”主要有两条路：旧版 HyperOS 3 / Android 16 上让 西米露（HyperCeiler）移除 OTA 验证后再本地安装，以及利用旧 Updater 的校验缺陷替换安装包。前者在 Android 17 + HyperOS 4 上无法激活，后者只在其他旧机型/旧固件上验证过，<strong>没有证据适用于你这台 18 Fold 的 4.0.100.3 Beta</strong>。不建议拿当前机器试错误安装包：轻则清数据，重则变砖或失去 OTA。</p>
      <p>根类项目（例如社区里的 O3 Root 临时提权流程）风险更高，且只验证到 4.0.26 等较早版本，当前 Beta 上未确认兼容，因此 FoldKit 不会把它们做成“一键”按钮。想先把现有系统用好，换字体和主题是风险最低、反馈最直观的一步。</p>
    </section>
  `;
}

/* ---------- task dock and jobs ---------- */
function updateJobState(job) {
  if (!job) return;
  state.lastJob = job;
  if (["queued", "running"].includes(job.status)) {
    state.jobActive = job;
  } else if (state.jobActive && state.jobActive.id === job.id) {
    state.jobActive = null;
  }
}

function adoptJob(job) {
  updateJobState(job);
  state.dockHidden = false;
  renderTaskDock();
  const editing = document.activeElement && ["INPUT", "TEXTAREA"].includes(document.activeElement.tagName);
  if (!editing) renderPage();
  pollJobLoop(job.id);
}

function renderTaskDock() {
  const root = $("#task-root");
  if (!root) return;
  const job = state.lastJob;
  if (!job || state.dockHidden || state.stopped) {
    root.innerHTML = "";
    return;
  }
  const running = ["queued", "running"].includes(job.status);
  const statusClass = job.status === "success" ? "success" : job.status === "error" ? "error" : "";
  const iconHtml = running ? '<span class="spinner"></span>' : icon(job.status === "success" ? "check" : "alert", 16);
  const statusLabel = running ? (job.status === "queued" ? "排队中" : "进行中") : job.status === "success" ? "已完成" : "未完成";
  const lines = (job.logs || []).slice(-30);
  const logsHtml = lines.length
    ? lines.map((line) => `<div class="log-line ${esc(line.level || "info")}"><span class="log-at">${esc(line.at || "")}</span><span class="log-text">${esc(line.text || "")}</span></div>`).join("")
    : '<div class="terminal-empty">等待日志…</div>';
  const guideAction = job.status === "success" && job.result && job.result.show_guide
    ? `<button class="btn primary small" type="button" data-task-guide="${esc(job.result.font_id || "")}">查看下一步 ${icon("arrowRight", 13)}</button>`
    : "";
  root.innerHTML = `
    <section class="task-dock" role="status" aria-live="polite">
      <div class="task-head ${statusClass}">
        <span class="task-head-icon">${iconHtml}</span>
        <div class="task-head-copy"><strong>${esc(job.title || "FoldKit 任务")}</strong><small>${statusLabel} · ${esc(job.message || "")}</small></div>
        <button class="task-close" type="button" data-close-task aria-label="收起任务面板">${icon("x", 14)}</button>
      </div>
      <div class="task-progress">
        <div class="progress"><i style="width:${Math.max(running ? 3 : 0, job.progress || 0)}%"></i></div>
        <div class="task-progress-meta"><span>${running ? "可以继续在手机上操作，但请不要关闭手机画面" : "任务已结束"}</span><span>${job.progress || 0}%</span></div>
      </div>
      <div class="task-logs" id="task-logs">${logsHtml}</div>
      <div class="task-actions">${guideAction}</div>
    </section>`;
  const logBox = $("#task-logs");
  if (logBox) logBox.scrollTop = logBox.scrollHeight;
}

async function pollJobLoop(jobId) {
  if (state.stopped) return;
  if (state.pollingJobId && state.pollingJobId !== jobId) return;
  state.pollingJobId = jobId;
  try {
    const payload = await apiRequest(`/api/jobs/${jobId}`);
    const job = payload.job;
    const wasTerminal = state.lastJob && state.lastJob.id === jobId && ["success", "error"].includes(state.lastJob.status);
    updateJobState(job);
    renderTaskDock();
    if (["queued", "running"].includes(job.status)) {
      state.jobTimer = window.setTimeout(() => pollJobLoop(jobId), 450);
      return;
    }
    state.pollingJobId = null;
    if (!wasTerminal) {
      if (job.status === "success") {
        toast(job.result && job.result.summary ? job.result.summary : "任务已完成", "good");
      } else {
        toast(job.error || "任务没有完成", "bad");
      }
      await refreshOverview(false);
      if (job.status === "success" && job.result && job.result.show_guide) {
        openCoachModal(job.result.font_id || null);
      }
    }
  } catch (error) {
    state.pollingJobId = null;
    if (!state.stopped) {
      if (state.lastJob && state.lastJob.id === jobId) {
        state.lastJob = { ...state.lastJob, status: "error", error: error.message, message: "无法获取任务进度" };
        state.jobActive = null;
        renderTaskDock();
      }
      toast(error.message, "bad");
    }
  }
}

async function startJob(path, body = {}) {
  if (isJobActive()) {
    toast("上一个任务还没结束，稍等一下再点。", "bad");
    return;
  }
  try {
    const payload = await apiPost(path, body);
    if (payload.job) {
      state.dockHidden = false;
      state.lastJob = payload.job;
      state.jobActive = ["queued", "running"].includes(payload.job.status) ? payload.job : null;
      state.pollingJobId = payload.job.id;
      renderTaskDock();
      renderPage();
      pollJobLoop(payload.job.id);
    }
  } catch (error) {
    toast(error.message, "bad");
  }
}

/* ---------- modal live screen ---------- */
function closeModal() {
  if (state.screenTimer) {
    window.clearInterval(state.screenTimer);
    state.screenTimer = null;
  }
  const image = $("#live-screen-img");
  if (image && image.dataset.objectUrl) URL.revokeObjectURL(image.dataset.objectUrl);
  state.modalType = null;
  const root = $("#modal-root");
  if (root) root.innerHTML = "";
  document.body.classList.remove("modal-open");
}

async function refreshLiveScreen() {
  const image = $("#live-screen-img");
  const placeholder = $("#live-placeholder");
  if (!image || state.modalType === null) return;
  try {
    const response = await fetch(`/api/screen.png?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) {
      let message = "暂时读不到手机画面";
      const payload = await response.json().catch(() => null);
      if (payload && payload.error) message = payload.error;
      throw new Error(message);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const old = image.dataset.objectUrl;
    image.dataset.objectUrl = url;
    image.src = url;
    image.hidden = false;
    if (old) URL.revokeObjectURL(old);
    if (placeholder) placeholder.style.display = "none";
  } catch (error) {
    if (placeholder) {
      placeholder.style.display = "flex";
      placeholder.innerHTML = `<span>${esc(error.message)}</span><span style="color:var(--faint)">确保手机解锁并保持连接，画面每 2 秒自动刷新。</span>`;
    }
    if (!image.dataset.objectUrl) image.hidden = true;
  }
}

function startLiveScreen() {
  refreshLiveScreen();
  if (state.screenTimer) window.clearInterval(state.screenTimer);
  state.screenTimer = window.setInterval(refreshLiveScreen, 2000);
}

function openCoachModal(fontId = null) {
  closeModal();
  const fonts = (state.data && state.data.fonts) || [];
  const font = fonts.find((item) => item.id === fontId) || null;
  const title = font ? `把「${font.name}」装进手机` : "手机端操作台";
  const filename = font ? font.filename : "你刚发送的 TTF 文件";
  state.modalType = "coach";
  const root = $("#modal-root");
  root.innerHTML = `
    <div class="modal-backdrop" data-modal-backdrop>
      <section class="coach-modal" role="dialog" aria-modal="true" aria-labelledby="coach-title">
        <header class="coach-head">
          <div>
            <span class="eyebrow">${font ? "Ready on your phone" : "Live coach"}</span>
            <h2 id="coach-title">${esc(title)}</h2>
            <p>${font ? `已发送 ${esc(filename)} · 现在按下面四步在手机上完成` : "把手机保持在解锁状态，按下面四步完成字体应用"}</p>
          </div>
          <button class="icon-button" type="button" data-modal-close aria-label="关闭">${icon("x", 17)}</button>
        </header>
        <div class="coach-body">
          <div>
            <ol class="coach-steps">
              <li><strong>在手机上点「+ 导入字体」。</strong><span class="soft">OpenDIYFont 已经打开了。按钮在页面右下角。</span></li>
              <li><strong>在文件选择器里找到文件。</strong><span class="soft">切到「浏览」→「下载」，在 Download 根目录找 <span class="inline-code">${esc(filename)}</span>；看不到时用右上角搜索文件名。勾选后点右下角「确定」。</span></li>
              <li><strong>点选刚导入的字体，按提示点「应用」。</strong><span class="soft">如果弹出 Shizuku 授权，请选「始终允许」。这一步的授权只能由你在手机上点。</span></li>
              <li><strong>在小米主题详情页点底部「应用」。</strong><span class="soft">完成后回到桌面看效果。想换回来，在 OpenDIYFont 里点「一键恢复系统默认字体」。</span></li>
            </ol>
            <div class="coach-foot-note">发送只是把 TTF 放进手机并打开工具，不会自动改字体。右侧画面每 2 秒刷新，只在你打开这个窗口时读取；页面不会保存截图。</div>
          </div>
          <div class="live-phone" id="live-phone-box">
            <div class="live-head"><span><i class="live-dot"></i>手机实时画面</span><span>只读 · 自动刷新</span></div>
            <div class="live-screen">
              <div class="live-placeholder" id="live-placeholder"><span class="spinner"></span><span>正在读取手机画面…</span></div>
              <img id="live-screen-img" alt="手机当前屏幕" hidden>
            </div>
          </div>
        </div>
        <footer class="coach-foot">
          <p>需要时可以在手机和 Mac 之间来回操作，窗口保持打开即可。</p>
          <div class="actions">
            <button class="btn ghost small" type="button" data-launch-app="opendiy">${icon("phone", 14)} 打开 OpenDIYFont</button>
            <button class="btn primary small" type="button" data-action="coach-done">我完成了</button>
          </div>
        </footer>
      </section>
    </div>`;
  document.body.classList.add("modal-open");
  startLiveScreen();
  const focusTarget = $(".coach-modal .btn.primary", root);
  if (focusTarget) window.setTimeout(() => focusTarget.focus(), 60);
}

function openScreenModal() {
  closeModal();
  state.modalType = "screen";
  const root = $("#modal-root");
  root.innerHTML = `
    <div class="modal-backdrop" data-modal-backdrop>
      <section class="coach-modal screen-modal" role="dialog" aria-modal="true" aria-labelledby="screen-title">
        <header class="coach-head">
          <div>
            <span class="eyebrow">Live screen</span>
            <h2 id="screen-title">手机实时画面</h2>
            <p>只在打开时通过 ADB 截屏，画面不会保存到磁盘。</p>
          </div>
          <button class="icon-button" type="button" data-modal-close aria-label="关闭">${icon("x", 17)}</button>
        </header>
        <div class="screen-big">
          <div class="live-screen" style="width:100%;aspect-ratio:2364/1672;background:#070907">
            <div class="live-placeholder" id="live-placeholder"><span class="spinner"></span><span>正在读取手机画面…</span></div>
            <img id="live-screen-img" alt="手机当前屏幕" hidden>
          </div>
        </div>
        <footer class="coach-foot">
          <p>手机需要保持解锁与在线；如果画面停在锁屏，请先唤醒并解锁手机。</p>
          <div class="actions"><button class="btn ghost small" type="button" data-modal-close>关闭</button></div>
        </footer>
      </section>
    </div>`;
  document.body.classList.add("modal-open");
  startLiveScreen();
}

/* ---------- click / form handlers ---------- */
async function handleReconnect(button) {
  if (isJobActive()) return;
  state.connResult = { text: "正在扫描无线调试服务并尝试连接…", bad: false };
  const resultBox = $(".service-result") || null;
  if (resultBox) { resultBox.textContent = state.connResult.text; resultBox.classList.remove("bad"); }
  button.disabled = true;
  try {
    const payload = await apiPost("/api/device/reconnect");
    const lines = (payload.results || []).map((item) => `${item.ok ? "✓" : "·"} ${item.address}：${String(item.message || "").split("\n")[0]}`);
    const connected = Boolean(payload.connected);
    state.connResult = {
      text: `${connected ? "连接成功。" : "扫描到了服务，但还没连上。"}\n${lines.join("\n") || "没有发现可连接的 mDNS 服务。"}`,
      bad: !connected,
    };
    toast(connected ? "手机已重新连接" : "没找到可连接的手机，试试配对码", connected ? "good" : "bad");
  } catch (error) {
    state.connResult = { text: error.message, bad: true };
    toast(error.message, "bad");
  } finally {
    button.disabled = false;
    await refreshOverview(false);
  }
}

async function handlePair(form) {
  if (isJobActive()) return;
  const submit = $("#pair-submit", form);
  const data = new FormData(form);
  const body = { host: String(data.get("host") || "").trim(), port: String(data.get("port") || "").trim(), code: String(data.get("code") || "").trim() };
  if (!body.host || !body.port || !body.code) {
    toast("请把 IP 地址、配对端口和 6 位配对码都填上。", "bad");
    return;
  }
  if (submit) submit.disabled = true;
  let paired = false;
  try {
    const payload = await apiPost("/api/device/pair", body);
    const connects = payload.connects || [];
    const okConnect = connects.some((item) => item.ok);
    state.connResult = {
      text: `配对成功。${okConnect ? "已自动连接手机。" : "配对成功，但自动连接没有完成；请点击“扫描并重连”。"}\n${connects.map((item) => `${item.ok ? "✓" : "·"} ${item.address}：${String(item.message || "").split("\n")[0]}`).join("\n")}`,
      bad: !okConnect,
    };
    toast("配对成功", "good");
    paired = true;
    await refreshOverview(false);
    renderPage();
  } catch (error) {
    state.connResult = { text: error.message, bad: true };
    toast(error.message, "bad");
  } finally {
    if (submit) submit.disabled = false;
    if (!paired) await refreshOverview(false);
  }
}

async function handleLaunch(appId) {
  try {
    await apiPost("/api/apps/launch", { app: appId });
  } catch (error) {
    toast(error.message, "bad");
  }
}

async function handleQuit() {
  if (!window.confirm("退出 FoldKit 本地服务？手机上的组件、字体和当前连接都不会被改动；只是停止这台 Mac 上的工具箱页面。")) return;
  try {
    await apiPost("/api/shutdown", {});
  } catch (error) {
    // The server may close the connection before the response finishes.
  }
  state.stopped = true;
  if (state.screenTimer) window.clearInterval(state.screenTimer);
  if (state.jobTimer) window.clearTimeout(state.jobTimer);
  closeModal();
  const view = $("#view");
  if (view) {
    view.innerHTML = `
      <section class="panel empty-state" style="margin-top:10vh">
        <span class="eyebrow" style="justify-content:center">FoldKit stopped</span>
        <h2 class="section-title" style="margin:12px 0 8px;font-size:24px">FoldKit 已经休息了</h2>
        <p style="color:var(--muted);max-width:440px;margin:0 auto">手机上的字体、组件与当前连接都保持原样。需要时从应用程序或项目文件夹里重新打开 FoldKit 即可。</p>
      </section>`;
  }
  const taskRoot = $("#task-root");
  if (taskRoot) taskRoot.innerHTML = "";
  if (window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.foldkit) {
    window.webkit.messageHandlers.foldkit.postMessage("quit");
  }
}

document.addEventListener("click", (event) => {
  if (state.stopped) return;
  const backdrop = event.target.closest("[data-modal-backdrop]");
  if (backdrop && event.target === backdrop) {
    closeModal();
    return;
  }
  const modalClose = event.target.closest("[data-modal-close]");
  if (modalClose) {
    closeModal();
    return;
  }

  const nav = event.target.closest("[data-nav]");
  if (nav) {
    const target = nav.dataset.nav;
    if (target && PAGE_LABELS[target]) {
      state.pendingScroll = nav.dataset.scroll || null;
      if (state.page === target) {
        renderPage();
      } else {
        window.location.hash = target;
      }
    }
    return;
  }

  const filter = event.target.closest("[data-filter]");
  if (filter) {
    state.filter = filter.dataset.filter;
    renderPage();
    return;
  }

  const launch = event.target.closest("[data-launch-app]");
  if (launch) {
    handleLaunch(launch.dataset.launchApp);
    return;
  }

  const sendFont = event.target.closest("[data-send-font]");
  if (sendFont) {
    startJob(`/api/fonts/${encodeURIComponent(sendFont.dataset.sendFont)}/send`);
    return;
  }

  const sendMtz = event.target.closest("[data-send-mtz]");
  if (sendMtz) {
    startJob(`/api/fonts/${encodeURIComponent(sendMtz.dataset.sendMtz)}/send-mtz`);
    return;
  }

  const enableWeights = event.target.closest("[data-enable-weights]");
  if (enableWeights) {
    startJob(`/api/fonts/${encodeURIComponent(enableWeights.dataset.enableWeights)}/weights`);
    return;
  }

  const deviceOption = event.target.closest("[data-select-device]");
  if (deviceOption) {
    apiPost("/api/device/select", { serial: deviceOption.dataset.selectDevice })
      .then(() => { toast("已切换 ADB 通道", "good"); return refreshOverview(false); })
      .catch((error) => toast(error.message, "bad"));
    return;
  }

  const closeTask = event.target.closest("[data-close-task]");
  if (closeTask) {
    state.dockHidden = true;
    renderTaskDock();
    return;
  }

  const taskGuide = event.target.closest("[data-task-guide]");
  if (taskGuide) {
    openCoachModal(taskGuide.dataset.taskGuide || null);
    return;
  }

  const actionEl = event.target.closest("[data-action]");
  if (!actionEl || actionEl.disabled) return;
  const action = actionEl.dataset.action;
  if (action === "prepare") {
    startJob("/api/prepare");
  } else if (action === "install") {
    startJob("/api/install");
  } else if (action === "start-shizuku") {
    startJob("/api/shizuku/start");
  } else if (action === "reconnect") {
    handleReconnect(actionEl);
  } else if (action === "manual-refresh") {
    refreshOverview(true, true);
  } else if (action === "open-screen") {
    openScreenModal();
  } else if (action === "coach-done") {
    closeModal();
    toast("如果字体已经应用，随时可以回到 OpenDIYFont 恢复默认。", "good");
  } else if (action === "quit") {
    handleQuit();
  }
});

document.addEventListener("submit", (event) => {
  const form = event.target.closest("#pair-form");
  if (form) {
    event.preventDefault();
    handlePair(form);
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeModal();
});

window.addEventListener("hashchange", () => {
  const page = window.location.hash.replace(/^#/, "");
  if (!PAGE_LABELS[page] || page === state.page) return;
  state.page = page;
  if (state.data) {
    renderPage();
    updateChrome();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
});

window.addEventListener("beforeunload", () => {
  if (state.screenTimer) window.clearInterval(state.screenTimer);
});

function updateClock() {
  const clock = $("#clock");
  if (!clock) return;
  clock.textContent = new Date().toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit", hour12: false });
}

async function init() {
  const initialPage = window.location.hash.replace(/^#/, "");
  state.page = PAGE_LABELS[initialPage] ? initialPage : "overview";
  updateClock();
  window.setInterval(updateClock, 20_000);
  if (state.page !== "overview") {
    history.replaceState(null, "", `#${state.page}`);
  }
  updateChrome();
  await refreshOverview(false);
  window.setInterval(() => {
    if (!document.hidden && !state.stopped) refreshOverview(false);
  }, 4000);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
