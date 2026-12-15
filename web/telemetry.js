"use strict";

const settings = JSON.parse(document.querySelector("#payload").textContent);
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

const bilingual = {
  language: ["页面语言", "Page language"],
  objective: ["Linux 存储与互联遥测", "LINUX STORAGE & NETWORK TELEMETRY"],
  intro: [
    "为 PT、大盘与备份服务器打造的客观测评套件。高效测量硬盘稳态、并发 I/O、全球互联与多源 IP 质量。",
    "Built for PT seedboxes, storage VPS, and backup servers. Fast, objective disk endurance, concurrent I/O, global connectivity, and multi-source IP telemetry."
  ],
  taipei: ["台北时间", "Taipei time"],
  totalRuns: ["累计运行", "Total runs"],
  todayRuns: ["今日运行", "Today’s runs"],
  builder: ["一键命令生成器", "One-click command builder"],
  cliLang: ["报告语言", "Report language"],
  auto: ["自动", "Auto"],
  budget: ["时间预算", "Time budget"],
  budgetDefault: ["10m（默认）", "10m (Default)"],
  budgetQuick: ["5m（快速）", "5m (Quick)"],
  budgetDeep: ["20m（深度）", "20m (Deep)"],
  profile: ["平台", "Profile"],
  geekbench: ["CPU Geekbench", "CPU Geekbench"],
  gbDefault: ["gb6（默认）", "gb6 (Default)"],
  autoYes: ["自动确认", "Auto-yes"],
  skip: ["跳过", "Skip"],
  copy: ["复制", "Copy"],
  copied: ["已复制 ✔", "Copied ✔"],
  copyFailed: ["复制失败", "Copy failed"],
  showcase: ["三视图报告", "Three report views"],
  dimensions: ["测评维度", "Benchmark dimensions"],
  credits: ["致谢与底层工具", "Acknowledgments & upstream tools"],
  privacy: [
    "报告默认长期保存。公网 IP 自动打码，主机名会被移除，报告页禁止搜索引擎索引。",
    "Reports are retained by default. Public IPs are masked, hostnames are removed, and report pages carry no-index directives."
  ],
  dash: ["可视化看板", "Dashboard"],
  card: ["矢量战报图", "Visual Card"],
  terminal: ["极客终端卡", "Terminal"],
  dashDesc: ["关键指标一览、可排序中文/英文 FIO 矩阵、逐分钟持久曲线与三态平台检测。", "At-a-glance highlights, readable sortable FIO matrix, endurance curve, and 3-state platform checks."],
  cardDesc: ["分享一张独立矢量图，支持 SVG 与 2× PNG。", "Share a standalone vector report as SVG or 2× PNG."],
  terminalDesc: ["六页终端报告，保留 ANSI 高亮与精确列对齐。", "Read six pages of ANSI highlights and aligned terminal columns."],
  text: ["复制文本", "Copy Text"],
  nodeseek: ["复制 NodeSeek", "Copy NodeSeek"],
  markdown: ["复制 Markdown", "Copy Markdown"],
  png: ["导出 PNG (2×)", "Export PNG (2×)"],
  svg: ["导出 SVG", "Export SVG"],
  json: ["下载 JSON", "Download JSON"],
  exported: ["已导出", "Exported"],
  exportFailed: ["导出失败", "Export failed"],
  persist: ["长期保存", "Persistent"],
  ttl: ["约 {n} 分钟后到期", "Expires in ~{n} min"],
  views: ["报告视图", "Report views"],
  terminalTabs: ["终端分页", "Terminal pages"],
  prev: ["上一页", "Previous page"],
  next: ["下一页", "Next page"],
  keyboard: ["V 切换视图 · ← / → 翻页 · 1–6 跳转终端页", "V cycles views · ← / → changes pages · 1–6 opens terminal pages"],
  hardware: ["硬件与设备拓扑", "HARDWARE & DEVICE TOPOLOGY"],
  storageInventory: ["存储设备", "Storage inventory"],
  unmounted: ["未挂载", "Unmounted"],
  boxMode: ["非 Root / 共享主机", "Non-Root / Box"],
  bufferedIO: ["缓冲 I/O", "Buffered I/O"],
  natNote: ["NAT 出口 IP 可能由多个用户共享，平台与信誉结果反映该出口。", "NAT can share an exit IP across users. Platform access and reputation reflect that exit."],
  diskCapacity: ["磁盘容量", "Disk capacity"],
  used: ["已用", "Used"],
  free: ["可用", "Available"],
  total: ["总计", "Total"],
  core: ["核", "core"],
  cores: ["核", "cores"],
  elapsed: ["实际耗时", "Elapsed"],
  etaEst: ["预计", "Est"],
  stressWorkset: ["持久压测集", "Endurance set"],
  disk: ["硬盘综合评分", "Disk Quality Score"],
  oversell: ["超售指数 ↓", "Overselling Index ↓"],
  ip: ["IP 综合风控 ↓", "IP Composite Risk ↓"],
  grade: ["等级", "Grade"],
  ref: ["基准", "Ref"],
  sc: ["单核", "Single-Core"],
  mc: ["多核", "Multi-Core"],
  gbView: ["查看 Geekbench 详情 ↗", "View on Geekbench ↗"],
  open: ["开放", "Open"],
  blocked: ["阻断/超时", "Blocked"],
  empty: ["未测 / 未包含", "Skipped / Not Included"],
  noSamples: ["无逐分钟采样", "No per-minute samples"],
  radar: ["六维硬盘雷达", "6-Axis Disk Radar"],
  endurance: ["50% 容量持久曲线", "50% Capacity Endurance"],
  minute: ["分钟", "Minute"],
  phaseA: ["阶段 A · 顺序写入", "Phase A · Sequential Write"],
  phaseB: ["阶段 B · 随机混合", "Phase B · Random Mix"],
  stage: ["阶段", "Stage"],
  written: ["已写入", "Written"],
  avg: ["均速", "Avg"],
  retention: ["稳态保持", "Retention"],
  slcDrop: ["检测到缓外掉速", "SLC Drop"],
  steadyOk: ["稳态良好", "Steady"],
  hiSeq: ["峰值顺序读写 (1M Q32)", "Peak Sequential (1M Q32)"],
  hi4k: ["随机 4K IOPS (Q1 / Q64)", "Random 4K IOPS (Q1 / Q64)"],
  hiLat: ["底层延迟基线 (ioping)", "Access Latency (ioping)"],
  hiSust: ["持久写入稳态", "Sustained Endurance"],
  seekLat: ["Direct 寻道", "Direct Seek"],
  cacheLat: ["缓存读", "Cached Read"],
  syncLat: ["同步写", "Sync Write"],
  fio: ["FIO 读写性能矩阵", "FIO Read / Write Performance"],
  all: ["全部", "All"],
  seq: ["顺序大块", "Sequential"],
  rnd: ["随机小块", "Random 4K/8K"],
  prod: ["生产事务", "Production"],
  conc: ["并发场景", "Concurrency"],
  workload: ["测试场景", "Workload"],
  group: ["分类", "Group"],
  read: ["读", "Read"],
  write: ["写", "Write"],
  r99: ["读 p99", "Read p99"],
  w99: ["写 p99", "Write p99"],
  net: ["全球互联与 IP 质量", "Global Connectivity & IP Quality"],
  rtt: ["国际节点 RTT", "Global Hub RTT"],
  loss: ["丢包", "loss"],
  download: ["国际大文件下行", "Bulk Download"],
  ipProfile: ["IP 身份与共识画像", "IP Identity & Consensus"],
  risk: ["多源 API 风控构成", "Multi-API Risk Breakdown"],
  unlock: ["主流平台可达性", "Platform Reachability"],
  timeout: ["超时", "Timeout"],
  pass: ["放行", "Pass"],
  restricted: ["受限/需验证", "Restricted"],
  deny: ["拦截/拒访", "Denied"],
  denialRisk: ["加权拒访率", "Weighted Denial"],
  meta: ["元数据、介质寿命与耗时分布", "Metadata, Lifetime & Phase Timing"],
  metaRate: ["文件系统元数据 (10,000 × 4KB)", "Filesystem Metadata (10,000 × 4KB)"],
  phaseTiming: ["各阶段实际耗时与 ETA 校准", "Phase Timing & ETA Calibration"],
  create: ["创建", "Create"],
  stat: ["Stat", "Stat"],
  readOp: ["读取", "Read"],
  unlink: ["删除", "Unlink"],
  power: ["通电", "Power-on"],
  ext4: ["Ext4 超级块", "Ext4 superblock"],
  created: ["创建时间", "Created"],
  mounts: ["挂载次数", "Mount count"],
  lifetime: ["累计写入", "Lifetime writes"],
  sample: ["示例数据", "Sample Data"],
  dnsblChecked: ["已检", "checked"],
  dnsblSkipped: ["跳过", "skipped"],
  consensus: {
    residential: ["住宅/家宽", "Residential"],
    datacenter: ["机房/数据中心", "Datacenter"],
    mixed: ["混合/多源分歧", "Mixed / Disputed"],
    unknown: ["未知类型", "Unknown"]
  },
  tiers: [
    ["极低/接近独服", "轻度共享", "中度超售", "重度超售"],
    ["Near-Dedicated", "Light Sharing", "Moderate Oversell", "Heavy Oversell"]
  ],
  riskLevels: [
    ["低风控", "中等风控", "高风控"],
    ["Low Risk", "Medium Risk", "High Risk"]
  ],
  axes: [
    ["顺序", "4K", "延迟", "并发", "持久", "元数据"],
    ["Seq", "4K", "Lat", "Conc", "Sust", "Meta"]
  ],
  tabs: [
    ["全部", "基本信息", "硬盘矩阵", "持久时序", "互联与 IP", "元数据与寿命"],
    ["All", "Overview", "Disk Matrix", "Endurance", "Net & IP", "Meta & Life"]
  ],
  phaseLabels: {
    topo: ["拓扑", "Topo"],
    ioping: ["延迟", "ioping"],
    matrix: ["FIO 矩阵", "Matrix"],
    prod: ["生产", "Prod"],
    concurrency: ["并发", "Conc"],
    sustained_a: ["顺序持久", "Endur A"],
    sustained_b: ["混合持久", "Endur B"],
    network: ["互联", "Net"],
    ip_quality: ["IP 检测", "IP Qual"],
    meta: ["元数据", "Meta"],
    geekbench: ["Geekbench", "Geekbench"],
    cleanup: ["清理", "Clean"]
  },
  dim: [
    [
      ["系统与块设备", "Hybrid (SSD+HDD)、未挂载盘与非 Root / 共享主机"], ["量化评分", "硬盘综合分、超售指数与 Geekbench 6"],
      ["底层延迟", "ioping 寻道、缓存读与 O_SYNC 同步写"], ["FIO 性能矩阵", "写优先无预分配阻塞，顺序/4K/混合"],
      ["生产事务", "OLTP、Web 与 fsync 刷盘延迟"], ["多并发 I/O", "PT 做种、校验与并发备份模型"],
      ["稳态耐久", "速度自适应工作集、掉速检测与 iostat"], ["全球互联", "8 节点 RTT、大文件下行与 NAT / IPv6 支持"],
      ["多源 IP 质量", "同族锁 IPv4/v6、DNSBL 校验与三态平台检测"], ["元数据与耗时", "万级小文件、SMART/Ext4 与阶段 ETA 校准"]
    ],
    [
      ["Linux & storage", "Hybrid (SSD+HDD), unmounted disks & Non-Root / Box support"], ["Objective scores", "Disk score, overselling & Geekbench 6"],
      ["I/O latency", "ioping direct seek, cached & O_SYNC write"], ["FIO matrix", "Write-first zero-stall Seq, 4K & mixed I/O"],
      ["Production I/O", "OLTP, web & fsync commit latency"], ["Concurrent I/O", "PT seeding, hashing & backup concurrency"],
      ["Capacity endurance", "Speed-bounded endurance, retention & iostat"], ["Global connectivity", "8-hub RTT, bulk downloads & NAT / IPv6 support"],
      ["Multi-source IP", "IP-family locked risk, DNSBL & 3-state probes"], ["Metadata & ETA", "10k files, SMART/Ext4 & phase timing"]
    ]
  ]
};

const WORKLOAD_LABELS = {
  SEQ1M_W_Q32: ["顺序大块写 · 高队列 (1M Q32)", "Sequential Write · Peak (1M Q32)"],
  SEQ1M_R_Q32: ["顺序大块读 · 高队列 (1M Q32)", "Sequential Read · Peak (1M Q32)"],
  SEQ1M_W_Q1: ["顺序大块写 · 单队列 (1M Q1)", "Sequential Write · Single (1M Q1)"],
  SEQ1M_R_Q1: ["顺序大块读 · 单队列 (1M Q1)", "Sequential Read · Single (1M Q1)"],
  SEQ128K_50_50: ["顺序混合读写 50/50 (128K)", "Sequential Mixed 50/50 (128K)"],
  BUF1M_50_50: ["带缓存大块混合 (1M Buffered)", "Buffered Mixed 50/50 (1M)"],
  RND4K_R_Q1: ["4K 随机读 · 单线程延迟 (Q1)", "Random 4K Read · Latency (Q1)"],
  RND4K_W_Q1: ["4K 随机写 · 单线程延迟 (Q1)", "Random 4K Write · Latency (Q1)"],
  RND4K_R_Q16: ["4K 随机读 · 中并发 (Q16)", "Random 4K Read · Mid Queue (Q16)"],
  RND4K_W_Q16: ["4K 随机写 · 中并发 (Q16)", "Random 4K Write · Mid Queue (Q16)"],
  RND4K_R_Q64: ["4K 随机读 · 峰值吞吐 (Q64)", "Random 4K Read · Peak (Q64)"],
  RND4K_W_Q64: ["4K 随机写 · 峰值吞吐 (Q64)", "Random 4K Write · Peak (Q64)"],
  RND8K_70_30: ["8K 随机混合 70读/30写", "Random 8K Mixed 70R/30W"],
  RND16K_70_30: ["16K 随机混合 70读/30写", "Random 16K Mixed 70R/30W"],
  OLTP_8K_Q32: ["数据库 OLTP 混合 (8K Q32)", "Database OLTP (8K 70R/30W)"],
  WEB_16K_Q8: ["Web 服务混合负载 (16K Q8)", "Web Server Mixed (16K Q8)"],
  WAL_4K_FSYNC1: ["事务日志 WAL 强刷盘 (4K fsync=1)", "DB WAL Sync Commit (4K fsync=1)"],
  CONG_4K_FSYNC4: ["高并发同步写拥塞 (4K fsync=4)", "Congested Sync Write (4K fsync=4)"],
  PT_SEED_16K_32T: ["PT 多任务并发做种 (16K 32线程)", "PT Seeding Concurrency (16K 32T)"],
  PT_HASH_256K_16T: ["PT 并发文件校验 (256K 16线程)", "PT Hash Verification (256K 16T)"],
  BACKUP_64K_16T: ["并发备份混合读写 (64K 16线程)", "Concurrent Backup (64K 16T)"],
  BURST_4K_32T: ["小文件突发并发 (4K 32线程)", "Small-Block Burst (4K 32T)"]
};

let lang = settings.lang;
const L = {};
let toastTimer;

function localize() {
  const index = lang === "zh" ? 0 : 1;
  for (const [key, labels] of Object.entries(bilingual)) {
    if (Array.isArray(labels)) L[key] = labels[index];
    else L[key] = Object.fromEntries(Object.entries(labels).map(([k, v]) => [k, v[index]]));
  }
  document.documentElement.lang = index ? "en" : "zh-CN";
  $$("[data-label]").forEach(node => { if (L[node.dataset.label] !== undefined) node.textContent = L[node.dataset.label]; });
  $$("[data-label-aria]").forEach(node => { if (L[node.dataset.labelAria] !== undefined) node.setAttribute("aria-label", L[node.dataset.labelAria]); });
  $$("[data-lang]").forEach(button => { button.setAttribute("aria-pressed", button.dataset.lang === lang); });
}

function bindLanguage(render) {
  function update() {
    localize();
    render();
  }
  $$("[data-lang]").forEach(button => button.addEventListener("click", () => {
    lang = button.dataset.lang;
    update();
  }));
  update();
}

function el(tag, className, value) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (value !== undefined) node.textContent = value;
  return node;
}

function svg(tag, props = {}, value) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  Object.entries(props).forEach(([key, val]) => node.setAttribute(key, val));
  if (value !== undefined) node.textContent = value;
  return node;
}

const obj = value => value && typeof value === "object" && !Array.isArray(value) ? value : {};
const rows = value => Array.isArray(value) ? value.filter(row => Object.keys(obj(row)).length) : [];
const text = value => value === undefined || value === null || value === "" ? "—" : String(value);
function num(value) {
  if (typeof value !== "number" && (typeof value !== "string" || !value.trim())) return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}
const fmt = (value, digits = 1, suffix = "") => num(value) === null ? "—" : num(value).toFixed(digits) + suffix;
const fmtInt = (value, suffix = "") => num(value) === null ? "—" : Math.round(num(value)).toLocaleString("en-US") + suffix;
const ratio = (value, max) => value > 0 && max > 0 ? Math.min(value, max) / max : 0;
const empty = (label = L.empty) => el("p", "empty", label);
const pill = (label, color = "") => el("span", "pill" + (color ? " " + color : ""), label);
const hue = name => "var(--" + name + ")";
const svgInk = "#dce8f8", svgMuted = "#9eb0c9", svgGrid = "#2c3d55";

function choose(host, options, selected, set) {
  host.replaceChildren(...options.map(([value, label]) => {
    const button = el("button", "chip", label);
    button.type = "button";
    button.setAttribute("aria-pressed", value === selected);
    button.addEventListener("click", () => set(value));
    return button;
  }));
}

function meter(value, max, color) {
  const track = el("div", "metric-track");
  const fill = el("span");
  fill.style.width = (ratio(value, max) * 100) + "%";
  fill.style.background = color;
  track.append(fill);
  return track;
}

function toast(message) {
  const box = $("#toast");
  clearTimeout(toastTimer);
  box.textContent = message;
  toastTimer = setTimeout(() => { box.textContent = ""; }, 2400);
}

async function copyToClipboard(value) {
  try {
    await navigator.clipboard.writeText(value);
    return true;
  } catch {
    const input = el("textarea");
    const focus = document.activeElement;
    input.value = value;
    input.setAttribute("readonly", "");
    input.style.cssText = "position:fixed;inset:0 auto auto -999px";
    document.body.append(input);
    input.select();
    try {
      return document.execCommand("copy");
    } finally {
      input.remove();
      focus?.focus();
    }
  }
}

function fmtDurSec(sec) {
  const s = num(sec);
  if (s === null) return "—";
  if (s < 60) return s.toFixed(0) + "s";
  const m = Math.floor(s / 60);
  const r = Math.round(s % 60);
  return m + "m" + String(r).padStart(2, "0") + "s";
}

function initHome() {
  const groups = [
    ["cliLang", "-l", [["", "auto"], ["zh"], ["en"]]],
    ["budget", "-m", [["", "budgetDefault"], ["5", "budgetQuick"], ["20", "budgetDeep"]]],
    ["profile", "-p", [["", null, "auto"], ["dedicated"], ["vds"], ["vps"], ["container"]]],
    ["geekbench", "--gb", [["", "gbDefault"], ["gb5"], ["skip", "skip"]]],
    ["autoYes", "-y", [["-y"]]]
  ];
  const choices = new Map(groups.map(([key]) => [key, ""]));
  const code = $("#command");
  const copyButton = $("#copy-command");
  function command() {
    code.textContent = settings.command + groups.map(([key, flag]) => {
      const value = choices.get(key);
      return value ? " " + flag + (flag === "-y" ? "" : " " + value) : "";
    }).join("");
  }
  function render() {
    const options = $("#command-options");
    options.replaceChildren();
    for (const [key, flag, values] of groups) {
      const row = el("div", "option-row");
      const buttons = el("div", "chips");
      buttons.setAttribute("role", "group");
      buttons.setAttribute("aria-label", L[key]);
      row.append(el("strong", "", L[key]), buttons);
      options.append(row);
      choose(buttons, values.map(([value, label, display]) => [value, L[label] || display || value]), choices.get(key), value => {
        choices.set(key, flag === "-y" && choices.get(key) ? "" : value);
        $$(".chip", buttons).forEach((button, index) => {
          button.setAttribute("aria-pressed", values[index][0] === choices.get(key));
        });
        command();
      });
    }
    $("#dimensions").replaceChildren(...L.dim.map(([title, detail]) => {
      const tile = el("article", "panel");
      tile.append(el("h3", "", title), el("p", "dim-detail", detail));
      return tile;
    }));
    command();
  }
  let copyTimer;
  copyButton.addEventListener("click", async () => {
    clearTimeout(copyTimer);
    try {
      copyButton.textContent = await copyToClipboard(code.textContent) ? L.copied : L.copyFailed;
    } catch {
      copyButton.textContent = L.copyFailed;
    }
    copyTimer = setTimeout(() => { copyButton.textContent = L.copy; }, 1800);
  });
  const start = Date.parse(settings.taipei.replace(" ", "T") + "+08:00");
  const loaded = performance.now();
  if (Number.isFinite(start)) {
    setInterval(() => {
      $("#taipei-clock").textContent = new Date(start + performance.now() - loaded + 28800000)
        .toISOString().slice(0, 19).replace("T", " ");
    }, 1000);
  }
  bindLanguage(render);
}

function initReport() {
  const data = settings.data;
  const t = obj(data.topology), plan = obj(data.plan), selected = obj(data.selected);
  const permitted = (key, flag = key) => !Object.hasOwn(selected, flag) || selected[flag] ? data[key] : null;
  const disk = obj(permitted("disk_score")), over = obj(permitted("overselling")), cpu = obj(permitted("geekbench"));
  const ip = obj(permitted("ip_quality")), sus = obj(permitted("sustained")), net = obj(permitted("network"));
  const ioping = obj(permitted("ioping"));
  const metadata = obj(permitted("metadata", "meta")), life = obj(permitted("lifetime", "meta"));
  const phaseTimings = obj(data.phase_timings), etaAcc = obj(data.eta_accuracy);
  let mode = 0, page = 0, metric = "bw_mbs", group = "all", region = "All";
  let sort = { key: "", reverse: false };
  const tabs = $$("#terminal-tabs button");
  const modeButtons = $$("#mode-tabs button");

  const fioRows = [
    ...rows(permitted("matrix")).map(row => ({ row, group: /^RND/.test(row.name) ? "rnd" : "seq" })),
    ...rows(permitted("production", "prod")).map(row => ({ row, group: "prod" })),
    ...rows(permitted("concurrency")).map(row => ({ row, group: "conc" }))
  ].filter(({ row }) => row.name && !row.error);
  const fioByName = new Map(fioRows.map(item => [item.row.name, item.row]));

  function art(key, host) {
    if (host.dataset.current !== key) {
      host.replaceChildren($("#art-" + key).content.cloneNode(true));
      host.dataset.current = key;
    }
  }

  function goPage(index) {
    page = (index + tabs.length) % tabs.length;
    tabs.forEach((button, i) => button.setAttribute("aria-pressed", i === page));
    $("#terminal-index").textContent = (page + 1) + "/" + tabs.length;
    if (mode === 2) art(settings.pages[page], $("#terminal-art"));
  }

  function showMode(index) {
    mode = (index + modeButtons.length) % modeButtons.length;
    modeButtons.forEach((button, i) => {
      button.setAttribute("aria-pressed", i === mode);
      document.getElementById(button.getAttribute("aria-controls")).hidden = i !== mode;
    });
    if (mode === 1) art("card", $("#card-art"));
    if (mode === 2) goPage(page);
  }

  function gauge(score, color) {
    const label = score === null ? "N/A" : fmt(score);
    const graphic = svg("svg", { viewBox: "0 0 100 100", class: "gauge", role: "img", "aria-label": label + " / 100" });
    const ring = { cx: 50, cy: 50, r: 42, fill: "none", "stroke-width": 7.5 };
    graphic.append(svg("circle", { ...ring, stroke: svgGrid }));
    if (score > 0) {
      graphic.append(svg("circle", {
        ...ring, stroke: color, transform: "rotate(-90 50 50)", "stroke-linecap": "round",
        pathLength: 100, "stroke-dasharray": "100 100", "stroke-dashoffset": 100 - ratio(score, 100) * 100, class: "gauge-arc"
      }));
    }
    graphic.append(svg("text", {
      x: 50, y: 57, "text-anchor": "middle",
      textLength: Math.min(64, label.length * 12), lengthAdjust: "spacingAndGlyphs"
    }, label));
    return graphic;
  }

  function detail(...children) {
    const box = el("div", "kpi-detail");
    box.append(...children.filter(Boolean));
    return box;
  }

  function probeState(probe) {
    if (!probe) return { state: "unknown", mark: "—", detail: "" };
    if (probe.state === "pass" || probe.state === "restricted" || probe.state === "denied") {
      const mark = probe.state === "pass" ? "✔" : probe.state === "restricted" ? "◐" : "✘";
      const det = probe.detail || (probe.code ? "HTTP " + probe.code : "");
      return { state: probe.state, mark, detail: det };
    }
    if (probe.ok === true) return { state: "pass", mark: "✔", detail: probe.code ? "HTTP " + probe.code : L.pass };
    if (probe.ok === false) return { state: "denied", mark: "✘", detail: probe.code ? "HTTP " + probe.code : L.deny };
    return { state: "unknown", mark: "—", detail: "" };
  }

  function enduranceSummary() {
    const s = obj(sus.summary);
    if (num(s.retention_pct) !== null) return s;
    const pts = rows(sus.timeline).filter((p, i) => settings.phases[i] && num(p.w_mb) !== null);
    if (pts.length < 2) return {};
    const firstSlice = pts.slice(0, Math.min(2, pts.length));
    const lastSlice = pts.slice(-Math.min(2, pts.length));
    const initW = firstSlice.reduce((a, p) => a + num(p.w_mb), 0) / firstSlice.length;
    const steadyW = lastSlice.reduce((a, p) => a + num(p.w_mb), 0) / lastSlice.length;
    if (initW <= 0) return {};
    const ret = Math.round((steadyW / initW) * 1000) / 10;
    return {
      initial_w_mb: Math.round(initW * 10) / 10,
      steady_w_mb: Math.round(steadyW * 10) / 10,
      retention_pct: ret,
      slc_drop_detected: ret < 65 && initW >= 100
    };
  }

  function renderKpis() {
    const specs = el("div");
    specs.append(el("span", "kicker", L.hardware), el("h2", "", text(t.cpu_model)));
    const cores = num(t.cpu_cores), coreLabel = cores === 1 ? L.core : L.cores;
    const tagRow = el("div", "hw-meta-tags");
    if (cores !== null) tagRow.append(pill(cores + " " + coreLabel + (t.cpu_mhz && t.cpu_mhz !== "N/A" ? " · " + t.cpu_mhz : ""), "cyan"));
    if (t.mem) tagRow.append(pill("RAM " + String(t.mem).split(" ")[0], "subtle"));
    if (t.disk_model) tagRow.append(pill(text(t.disk_model), "subtle"));
    if (t.effective_media) {
      const hybrid = t.effective_media === "Hybrid";
      tagRow.append(pill(hybrid ? "Hybrid (SSD+HDD)" : text(t.effective_media), hybrid ? "violet" : "cyan"));
    }
    if (t.non_root === true) tagRow.append(pill(L.boxMode, "violet"));
    if (t.network_mode) tagRow.append(pill(text(t.network_mode), t.nat_detected ? "violet" : "cyan"));
    if (plan.buffered_mode === true) tagRow.append(pill(L.bufferedIO, "amber"));
    if (t.fs_type) tagRow.append(pill(text(t.fs_type) + (t.scheduler && t.scheduler !== "?" ? " · " + t.scheduler : ""), "subtle"));
    if (t.trim_supported !== undefined) tagRow.append(pill("TRIM " + (t.trim_supported ? "✔" : "✘"), t.trim_supported ? "green" : "subtle"));
    specs.append(tagRow);

    const sub = el("div", "hw-subline");
    if (t.os) sub.append(el("span", "", text(t.os)));
    if (data.report_time) sub.append(el("span", "mono", text(data.report_time)));
    const elMin = num(data.elapsed_min);
    const estMin = num(etaAcc.estimated_min) ?? num(plan.est_total_min);
    const deltaPct = num(etaAcc.delta_pct);
    if (elMin !== null) {
      let etaLabel = L.elapsed + " " + fmt(elMin, 1, "m");
      if (estMin !== null) {
        etaLabel += " · " + L.etaEst + " " + fmt(estMin, 1, "m");
        if (deltaPct !== null) etaLabel += " (" + (deltaPct > 0 ? "+" : "") + fmt(deltaPct, 1, "%") + ")";
      }
      sub.append(pill(etaLabel, deltaPct !== null && Math.abs(deltaPct) <= 20 ? "green" : "cyan"));
    }
    specs.append(sub);
    const detectedDisks = rows(t.disks), unmountedDisks = rows(t.unmounted_disks);
    if (t.hybrid_detected || detectedDisks.length > 1 || unmountedDisks.length) {
      const storage = el("div", "hw-storage");
      const inventory = el("div", "hw-storage-pills");
      storage.append(el("b", "", L.storageInventory), inventory);
      const unmounted = new Set(unmountedDisks.map(disk => disk.dev));
      for (const [disks, isUnmounted] of [[detectedDisks.filter(disk => !unmounted.has(disk.dev)), false],
                                          [unmountedDisks, true]]) {
        for (const disk of disks) {
          const label = [isUnmounted ? disk.dev || disk.name : disk.name || disk.dev, disk.media,
                         num(disk.size_gb) === null ? "" : fmt(disk.size_gb, 1, " GiB"),
                         isUnmounted ? L.unmounted : ""].filter(Boolean).join(" · ");
          if (label) inventory.append(pill(label, isUnmounted ? "amber" : disk.media === "Hybrid" ? "violet" : "subtle"));
        }
      }
      specs.append(storage);
    }

    const capacity = el("div", "capacity"), capTitle = el("div", "capacity-title");
    const capValues = el("div", "cap-values mono"), capTrack = el("div", "cap-track");
    const [used, avail, total] = ["used", "avail", "total"].map(key => num(plan["disk_" + key + "_gb"]));
    const usedPart = ratio(used, total), availPart = Math.min(1 - usedPart, ratio(avail, total));
    capTitle.append(el("b", "", L.diskCapacity), el("span", "mono", fmt(used === null || !total ? null : usedPart * 100, 1, "%")));
    for (const [label, value] of [[L.used, used], [L.free, avail], [L.total, total]]) {
      capValues.append(el("span", "", label + " " + fmt(value, 1, " GB")));
    }
    for (const [fraction, color] of [[usedPart, "green"], [availPart, "cyan"]]) {
      const fill = el("span");
      fill.style.width = (fraction * 100) + "%";
      fill.style.background = hue(color);
      capTrack.append(fill);
    }
    capacity.append(capTitle, capTrack, capValues);
    const effGb = num(plan.stress_effective_gb), targetGb = num(plan.stress_file_gb);
    if (targetGb !== null) {
      const foot = el("div", "cap-foot");
      const setTxt = effGb !== null && effGb < targetGb
        ? `${L.stressWorkset} ${fmt(effGb, 1, " GB")} / ${fmt(targetGb, 1, " GB")}`
        : `${L.stressWorkset} ${fmt(targetGb, 1, " GB")}`;
      foot.append(pill(setTxt, "subtle"));
      if (plan.ioengine) foot.append(pill(`${plan.ioengine} · direct=${plan.direct ?? 1}`, "subtle"));
      capacity.append(foot);
    }
    $("#hardware").replaceChildren(specs, capacity);

    // 4 Hero KPI Cards
    const ds = num(disk.score), os = num(over.score), risk = num(ip.composite_risk);
    const diskHue = ds >= 70 ? "green" : ds >= 45 ? "amber" : "rose";
    const oversellHue = os > 60 ? "rose" : os > 35 ? "amber" : "green";
    const riskHue = risk > 55 ? "rose" : risk > 25 ? "amber" : "green";
    const tier = /^t[0-3]$/.test(over.tier) ? L.tiers[Number(over.tier[1])] : text(over.tier);
    const riskTier = L.riskLevels[["low", "mid", "high"].indexOf(ip.composite_tier)];

    const seqW = num(fioByName.get("SEQ1M_W_Q32")?.w_bw_mbs);
    const rnd4kR = num(fioByName.get("RND4K_R_Q64")?.r_iops);
    const diskSub = el("div", "kpi-subgrid");
    if (disk.grade) diskSub.append(pill(L.grade + " " + disk.grade, diskHue));
    if (seqW !== null) diskSub.append(pill("Seq " + fmt(seqW, 0, " MB/s"), "subtle"));
    if (rnd4kR !== null) diskSub.append(pill("4K " + fmtInt(rnd4kR), "subtle"));

    const overSub = el("div", "kpi-subgrid");
    if (over.media) overSub.append(pill(L.ref + " · " + over.media, "violet"));
    for (const [k, lbl] of [["d_bw", "BW"], ["d_4k", "4K"], ["d_lat", "Lat"], ["d_drop", "Drop"]]) {
      if (over[k] && over[k] !== "N/A") overSub.append(pill(lbl + " " + over[k], "subtle"));
    }

    const cpuMetrics = el("div", "cpu-metrics");
    const cpuScores = [num(cpu.single_core), num(cpu.multi_core)];
    if (cpuScores.some(value => value !== null)) {
      cpuMetrics.append(pill(text(cpu.version || "Geekbench"), "violet"));
      cpuScores.forEach((value, i) => {
        const line = el("div", "metric-title");
        line.append(el("span", "", i === 0 ? L.sc : L.mc), el("b", "mono", fmtInt(value)));
        const bar = svg("svg", { viewBox: "0 0 100 5", preserveAspectRatio: "none", class: "cpu-gauge", "aria-hidden": "true" });
        bar.append(
          svg("rect", { width: 100, height: 5, rx: 2.5, fill: svgGrid }),
          svg("rect", {
            width: 100 * ratio(value, Math.max(1, ...cpuScores)), height: 5, rx: 2.5,
            fill: hue(i === 0 ? "cyan" : "violet"), class: "cpu-gauge-fill"
          })
        );
        cpuMetrics.append(line, bar);
      });
      if (cpu.url && /^https:\/\/browser\.geekbench\.com\/v[56]\/cpu\/\d+$/.test(cpu.url)) {
        const a = el("a", "gb-link", L.gbView);
        a.href = cpu.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        cpuMetrics.append(a);
      }
    } else if (cpu.url && /^https:\/\/browser\.geekbench\.com\/v[56]\/cpu\/\d+$/.test(cpu.url)) {
      cpuMetrics.append(pill(text(cpu.version || "Geekbench"), "violet"));
      cpuMetrics.append(pill(text(cpu.note || (lang === "zh" ? "结果页受 CF 保护，请点击查看" : "Result behind Cloudflare")), "amber"));
      const a = el("a", "gb-link", L.gbView);
      a.href = cpu.url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      cpuMetrics.append(a);
    } else {
      cpuMetrics.append(empty());
    }

    const port = ip.port25_open;
    const dnsChecked = num(ip.dnsbl_checked) ?? num(ip.dnsbl_total) ?? 3;
    const dns = Array.isArray(ip.dnsbl_hits) ? ip.dnsbl_hits.length + "/" + dnsChecked : "—";
    const ipSub = el("div", "kpi-subgrid");
    if (ip.ip_family) ipSub.append(pill(ip.ip_family, "cyan"));
    if (ip.type_consensus && L.consensus[ip.type_consensus]) {
      const cTone = ip.type_consensus === "residential" ? "green" : ip.type_consensus === "mixed" ? "amber" : "violet";
      ipSub.append(pill(L.consensus[ip.type_consensus], cTone));
    }
    ipSub.append(
      pill("Port 25 · " + (port === true ? L.open : port === false ? L.blocked : "—"), port === true ? "green" : port === false ? "rose" : "subtle"),
      pill("DNSBL · " + dns, ip.dnsbl_hits?.length ? "rose" : "subtle")
    );

    const cards = [
      [L.disk, hue(diskHue), gauge(ds, hue(diskHue)), detail(el("span", "kpi-takeaway", ds === null ? L.empty : fmt(ds) + " / 100"), diskSub)],
      [L.oversell, hue(oversellHue), gauge(os, hue(oversellHue)), detail(el("span", "kpi-takeaway", os === null ? L.empty : tier), overSub)],
      [L.geekbench, hue("violet"), cpuMetrics],
      [L.ip, hue(riskHue), ...(!Object.keys(ip).length ? [empty()] : [
        gauge(risk, hue(riskHue)),
        detail(el("span", "kpi-takeaway", riskTier || (risk === null ? L.empty : fmt(risk) + " / 100")), ipSub)
      ])]
    ];
    $("#kpis").replaceChildren(...cards.map(([label, accent, ...contents]) => {
      const article = el("article", "panel kpi");
      article.style.setProperty("--kpi-accent", accent);
      const body = el("div", "kpi-body");
      body.append(...contents);
      article.append(el("h3", "", label), body);
      return article;
    }));
  }

  function renderHighlights() {
    const host = $("#highlights");
    if (!host) return;
    const cards = [];

    // 1. Peak Sequential 1M Q32
    const rSeq = num(fioByName.get("SEQ1M_R_Q32")?.r_bw_mbs) ?? num(fioByName.get("SEQ1M_R_Q1")?.r_bw_mbs);
    const wSeq = num(fioByName.get("SEQ1M_W_Q32")?.w_bw_mbs) ?? num(fioByName.get("SEQ1M_W_Q1")?.w_bw_mbs);
    const c1 = el("article", "hi-card");
    c1.append(el("div", "hi-label", L.hiSeq));
    const p1 = el("div", "hi-pair");
    const c1r = el("div", "hi-cell"); c1r.append(el("span", "", L.read), el("b", "c-cyan", fmt(rSeq, 1, " MB/s")));
    const c1w = el("div", "hi-cell"); c1w.append(el("span", "", L.write), el("b", "c-green", fmt(wSeq, 1, " MB/s")));
    p1.append(c1r, c1w);
    c1.append(p1);
    cards.push(c1);

    // 2. Random 4K (Q1 / Q64)
    const r4q1 = num(fioByName.get("RND4K_R_Q1")?.r_iops), r4q64 = num(fioByName.get("RND4K_R_Q64")?.r_iops);
    const w4q1 = num(fioByName.get("RND4K_W_Q1")?.w_iops), w4q64 = num(fioByName.get("RND4K_W_Q64")?.w_iops);
    const c2 = el("article", "hi-card");
    c2.append(el("div", "hi-label", L.hi4k));
    const l2 = el("div", "hi-list");
    const r2a = el("div", "hi-row"); r2a.append(el("span", "", L.read + " Q1 / Q64"), el("b", "mono", fmtInt(r4q1) + " / " + fmtInt(r4q64)));
    const r2b = el("div", "hi-row"); r2b.append(el("span", "", L.write + " Q1 / Q64"), el("b", "mono", fmtInt(w4q1) + " / " + fmtInt(w4q64)));
    l2.append(r2a, r2b);
    c2.append(l2);
    cards.push(c2);

    // 3. Access Latency (ioping)
    const shortIop = v => {
      if (!v || v === "N/A") return "—";
      const parts = String(v).split("/");
      return (parts[1] || parts[0]).trim();
    };
    const c3 = el("article", "hi-card");
    c3.append(el("div", "hi-label", L.hiLat));
    const l3 = el("div", "hi-list");
    for (const [lbl, k] of [[L.seekLat, "direct_seek"], [L.cacheLat, "cached_read"], [L.syncLat, "sync_write"]]) {
      const row = el("div", "hi-row");
      const label = k === "direct_seek" && ioping.direct_seek_direct === false
        ? lbl + " · " + L.bufferedIO : lbl;
      row.append(el("span", "", label), el("b", "mono", shortIop(ioping[k])));
      l3.append(row);
    }
    c3.append(l3);
    cards.push(c3);

    // 4. Sustained Endurance & Steady-State Retention
    const seq = obj(sus.seq_write);
    const es = enduranceSummary();
    const writtenGb = num(seq.w_bytes) !== null ? num(seq.w_bytes) / 1024 ** 3 : null;
    const c4 = el("article", "hi-card");
    const c4Head = el("div", "hi-label");
    c4Head.append(el("span", "", L.hiSust));
    if (num(es.retention_pct) !== null) {
      const retTone = es.slc_drop_detected ? "rose" : es.retention_pct >= 80 ? "green" : "amber";
      c4Head.append(pill(fmt(es.retention_pct, 0, "%") + " · " + (es.slc_drop_detected ? L.slcDrop : L.steadyOk), retTone));
    }
    c4.append(c4Head);
    const p4 = el("div", "hi-pair");
    const c4a = el("div", "hi-cell"); c4a.append(el("span", "", L.avg), el("b", "c-green", seq.error ? "ERR" : fmt(seq.w_bw_mbs, 1, " MB/s")));
    const c4b = el("div", "hi-cell"); c4b.append(el("span", "", L.written), el("b", "", seq.error ? "—" : fmt(writtenGb, 1, " GB")));
    p4.append(c4a, c4b);
    c4.append(p4);
    cards.push(c4);

    host.replaceChildren(...cards);
  }

  function chart(host, box, label) {
    const graphic = svg("svg", { viewBox: box, class: "chart", role: "group", "aria-label": label });
    const tip = el("div", "chart-tip");
    tip.hidden = true;
    tip.setAttribute("aria-hidden", "true");
    host.replaceChildren(graphic, tip);
    return [graphic, tip];
  }

  function tipTarget(host, tip, target, label) {
    target.setAttribute("tabindex", "0");
    target.setAttribute("aria-label", label.replaceAll("\n", ", "));
    const show = event => {
      tip.textContent = label;
      tip.hidden = false;
      const box = host.getBoundingClientRect(), targetBox = target.getBoundingClientRect();
      const x = event.type === "focus" ? targetBox.left + targetBox.width / 2 : event.clientX;
      const y = event.type === "focus" ? targetBox.top + Math.min(targetBox.height / 2, 45) : event.clientY;
      const left = Math.max(0, Math.min(host.clientWidth - tip.offsetWidth, x - box.left + 9));
      const top = Math.max(0, Math.min(host.clientHeight - tip.offsetHeight, y - box.top + 10));
      tip.style.left = left + host.scrollLeft + "px";
      tip.style.top = top + host.scrollTop + "px";
    };
    target.addEventListener("pointerenter", show);
    target.addEventListener("pointermove", show);
    target.addEventListener("focus", show);
    target.addEventListener("pointerleave", () => { if (document.activeElement !== target) tip.hidden = true; });
    target.addEventListener("blur", () => { tip.hidden = true; });
  }

  function renderRadar() {
    const host = $("#radar");
    const scores = ["s_seq", "s_4k", "s_lat", "s_conc", "s_sust", "s_meta"].map(key => num(disk[key]));
    if (scores.every(value => value === null)) {
      host.replaceChildren(empty());
      return;
    }
    const [chartSvg, tip] = chart(host, "0 0 410 296", L.radar);
    const point = (i, fraction) => {
      const angle = (i / 3 - .5) * Math.PI;
      return [205 + Math.cos(angle) * 104 * fraction, 148 + Math.sin(angle) * 104 * fraction];
    };
    const coords = points => points.map(pair => pair.join(",")).join(" ");
    for (const f of [.25, .50, .75, 1]) {
      chartSvg.append(
        svg("polygon", { points: coords(scores.map((_, i) => point(i, f))), stroke: svgGrid, fill: "none" }),
        svg("text", { x: 211, y: 148 - 104 * f + 9, fill: svgMuted, "font-size": 9 }, f * 100 + "%")
      );
    }
    const vertices = scores.map((v, i) => v === null ? null : point(i, ratio(v, 100)));
    scores.forEach((score, i) => {
      const [x, y] = point(i, 1), [lx, ly] = point(i, 1.25);
      chartSvg.append(
        svg("line", { x1: 205, y1: 148, x2: x, y2: y, stroke: svgGrid }),
        svg("text", {
          x: lx, y: ly + 4, fill: svgInk, "font-size": 12,
          "text-anchor": i % 3 === 0 ? "middle" : i < 3 ? "start" : "end"
        }, L.axes[i] + " " + text(score))
      );
    });
    if (vertices.every(Boolean)) {
      chartSvg.append(svg("polygon", {
        points: coords(vertices), fill: "#44eab1", "fill-opacity": .23,
        stroke: "#5fe2e7", "stroke-width": 2
      }));
    } else {
      vertices.forEach((a, i) => {
        const b = vertices[(i + 1) % vertices.length];
        if (a && b) chartSvg.append(svg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: "#5fe2e7", "stroke-width": 2 }));
      });
    }
    vertices.forEach((vertex, i) => {
      if (!vertex) return;
      const [cx, cy] = vertex;
      chartSvg.append(svg("circle", { cx, cy, r: 4, fill: "#7cf2bb", "pointer-events": "none" }));
      const target = svg("circle", { cx, cy, r: 10, fill: "transparent", class: "hover-target" });
      tipTarget(host, tip, target, L.axes[i] + " · " + scores[i] + " / 100");
      chartSvg.append(target);
    });
    const legend = el("div", "radar-legend");
    scores.forEach((score, i) => {
      const item = el("div", "radar-pill");
      item.append(el("span", "", L.axes[i]), el("b", "", score === null ? "—" : String(score)));
      legend.append(item);
    });
    host.append(legend);
  }

  function seriesRuns(values, project) {
    const runs = [];
    let run = [];
    values.forEach((value, index) => {
      if (value !== null) {
        run.push(project(value, index));
      } else if (run.length) {
        runs.push(run);
        run = [];
      }
    });
    if (run.length) runs.push(run);
    return runs;
  }

  function renderEndurance() {
    const summary = $("#endurance-summary"), host = $("#endurance"), seq = obj(sus.seq_write);
    const es = enduranceSummary();
    summary.replaceChildren();
    const metricGroup = el("div", "chart-summary-group");
    const legendGroup = el("div", "chart-summary-group");
    if (Object.keys(seq).length && !seq.error) {
      const bytes = num(seq.w_bytes);
      metricGroup.append(
        pill(L.written + " " + fmt(bytes === null ? null : bytes / 1024 ** 3, 1, " GB"), "green"),
        pill(L.avg + " " + fmt(seq.w_bw_mbs, 1, " MB/s"), "cyan"),
        pill("p99 " + fmt(seq.w_p99_ms, 1, " ms"), "subtle")
      );
      if (num(es.retention_pct) !== null) {
        const retTone = es.slc_drop_detected ? "rose" : es.retention_pct >= 80 ? "green" : "amber";
        metricGroup.append(pill(L.retention + " " + fmt(es.retention_pct, 1, "%"), retTone));
      }
    }
    const points = rows(sus.timeline);
    const values = ["w_mb", "w_await"].map(key => points.map(point => num(point[key])));
    if (values.every(series => series.every(value => value === null))) {
      if (metricGroup.children.length) summary.append(metricGroup);
      host.replaceChildren(empty(Object.keys(sus).length ? L.noSamples : L.empty));
      return;
    }
    legendGroup.append(pill(L.phaseA, "green"), pill(L.phaseB, "violet"));
    summary.append(metricGroup, legendGroup);

    const [chartSvg, tip] = chart(host, "0 0 670 278", L.endurance);
    const scales = values.map(series => series.reduce((max, v) => Math.max(max, v ?? 0), 1));
    const left = 56, right = 607, top = 34, bottom = 238, slot = (right - left) / points.length;
    const xAt = i => left + slot * (i + .5);
    const yAt = (v, idx) => bottom - (bottom - top) * ratio(v, scales[idx]);
    const green = "#4de896", amber = "#f8be56";
    const defs = svg("defs"), fade = svg("linearGradient", { id: "endurance-area", x2: "0", y2: "1" });
    fade.append(
      svg("stop", { "stop-color": green, "stop-opacity": .35 }),
      svg("stop", { offset: 1, "stop-color": green, "stop-opacity": .02 })
    );
    defs.append(fade);
    chartSvg.append(defs);
    points.forEach((point, i) => chartSvg.append(svg("rect", {
      x: left + i * slot, y: top, width: slot + .1, height: bottom - top,
      fill: settings.phases[i] ? "#142f30" : "#22253e"
    })));
    for (let i = 0; i <= 4; i++) {
      const y = bottom - (bottom - top) * i / 4;
      chartSvg.append(
        svg("line", { x1: left, y1: y, x2: right, y2: y, stroke: svgGrid }),
        svg("text", { x: left - 7, y: y + 4, "text-anchor": "end", fill: svgMuted, "font-size": 11 }, fmt(scales[0] * (i / 4))),
        svg("text", { x: right + 7, y: y + 4, fill: svgMuted, "font-size": 11 }, fmt(scales[1] * (i / 4)))
      );
    }
    chartSvg.append(
      svg("text", { x: left, y: 20, fill: green, "font-size": 12 }, "wMB/s"),
      svg("text", { x: right, y: 20, fill: amber, "font-size": 12, "text-anchor": "end" }, "w_await · ms"),
      svg("text", { x: 331, y: 274, fill: svgMuted, "font-size": 11, "text-anchor": "middle" }, L.minute)
    );
    const ticks = new Set(Array.from({ length: 8 }, (_, i) => Math.round(i * (points.length - 1) / 7)));
    points.forEach((point, i) => {
      if (ticks.has(i) && num(point.min) !== null) {
        chartSvg.append(svg("text", { x: xAt(i), y: 256, fill: svgMuted, "font-size": 11, "text-anchor": "middle" }, point.min));
      }
    });
    values.forEach((series, idx) => {
      const color = idx === 0 ? green : amber;
      for (const run of seriesRuns(series, (v, i) => [xAt(i), yAt(v, idx)])) {
        if (run.length === 1) {
          chartSvg.append(svg("circle", { cx: run[0][0], cy: run[0][1], r: 3, fill: color }));
          continue;
        }
        const coords = run.map(point => point.join(",")).join(" ");
        if (idx === 0) {
          chartSvg.append(svg("polygon", {
            points: run[0][0] + "," + bottom + " " + coords + " " + run.at(-1)[0] + "," + bottom,
            fill: "url(#endurance-area)"
          }));
        }
        const props = { points: coords, stroke: color, "stroke-width": 2, fill: "none" };
        if (idx === 1) props["stroke-dasharray"] = "6 5";
        chartSvg.append(svg("polyline", props));
      }
    });
    points.forEach((point, i) => {
      const target = svg("rect", {
        x: left + slot * i, y: top, width: slot,
        height: bottom - top, fill: "transparent", class: "minute-target"
      });
      const stage = settings.phases[i] ? L.phaseA : L.phaseB;
      tipTarget(host, tip, target, [
        L.minute + " " + text(point.min), L.stage + " · " + stage,
        "rMB/s  " + text(point.r_mb), "wMB/s  " + text(point.w_mb), "r/s    " + text(point.r_s),
        "w/s    " + text(point.w_s), "w_await  " + text(point.w_await) + " ms", "%util  " + text(point.util)
      ].join("\n"));
      chartSvg.append(target);
    });
  }

  function fioValue(row, direction, kind) {
    const value = num(row[direction + "_" + kind]), iops = num(row[direction + "_iops"]);
    return value === 0 && iops === 0 ? null : value;
  }

  function workloadTitle(name) {
    const entry = WORKLOAD_LABELS[name];
    return entry ? entry[lang === "zh" ? 0 : 1] : name;
  }

  function renderFio() {
    const filters = $("#fio-controls"), content = $("#fio-content");
    filters.replaceChildren();
    const filtered = fioRows.filter(item => group === "all" || item.group === group);
    if (!fioRows.length) {
      content.replaceChildren(empty());
      return;
    }
    const metricButtons = el("div", "chips"), groupButtons = el("div", "chips");
    filters.append(groupButtons, metricButtons);
    const change = (setting, value) => {
      if (setting === "metric") {
        metric = value;
        sort = { key: "", reverse: false };
      } else group = value;
      renderFio();
      $$(".chip[aria-pressed='true']", filters)[setting === "metric" ? 1 : 0]?.focus();
    };
    choose(groupButtons, ["all", "seq", "rnd", "prod", "conc"].map(key => [key, L[key]]), group, value => change("group", value));
    choose(metricButtons, [["bw_mbs", "MB/s"], ["iops", "IOPS"], ["p99_ms", "p99 ms"]], metric, value => change("metric", value));
    if (!filtered.length) {
      content.replaceChildren(empty());
      return;
    }
    const digits = metric === "iops" ? 0 : 2;
    const maximum = filtered.reduce((max, { row }) => Math.max(max, fioValue(row, "r", metric), fioValue(row, "w", metric)), 1);
    const columns = [
      ["name", L.workload, item => workloadTitle(String(item.row.name))],
      ["group", L.group, item => L[item.group]],
      ["r", L.read + " (" + (metric === "bw_mbs" ? "MB/s" : metric === "iops" ? "IOPS" : "ms") + ")", item => fioValue(item.row, "r", metric)],
      ["w", L.write + " (" + (metric === "bw_mbs" ? "MB/s" : metric === "iops" ? "IOPS" : "ms") + ")", item => fioValue(item.row, "w", metric)]
    ];
    if (metric !== "p99_ms") {
      columns.push(
        ["r99", L.r99, item => fioValue(item.row, "r", "p99_ms")],
        ["w99", L.w99, item => fioValue(item.row, "w", "p99_ms")]
      );
    }
    const host = el("div", "fio-scroll"), table = el("table", "fio-table");
    const thead = el("thead"), header = el("tr"), body = el("tbody");
    columns.forEach(([key, label, get]) => {
      const current = sort.key === key, th = el("th");
      th.setAttribute("scope", "col");
      if (current) {
        th.setAttribute("aria-sort", sort.reverse ? "descending" : "ascending");
        filtered.sort((a, b) => {
          const x = get(a), y = get(b);
          if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1;
          return (typeof x === "string" ? x.localeCompare(y, lang) : x - y) * (sort.reverse ? -1 : 1);
        });
      }
      const button = el("button", "", label + (current ? sort.reverse ? " ↓" : " ↑" : ""));
      button.value = key;
      button.addEventListener("click", () => {
        sort = { key, reverse: current ? !sort.reverse : key !== "name" && key !== "group" };
        renderFio();
        $$("th button", content).find(b => b.value === key)?.focus();
      });
      th.append(button);
      header.append(th);
    });
    const groupTone = { seq: "cyan", rnd: "green", prod: "amber", conc: "violet" };
    filtered.forEach(item => {
      const tr = el("tr");
      for (const [key, , get] of columns) {
        const td = el("td"), value = get(item);
        if (key === "name") {
          const wrap = el("div", "fio-workload");
          wrap.append(el("span", "fio-workload-title", workloadTitle(item.row.name)));
          if (WORKLOAD_LABELS[item.row.name]) wrap.append(el("span", "fio-workload-code mono", item.row.name));
          td.append(wrap);
        } else if (key === "group") {
          td.append(pill(L[item.group], groupTone[item.group] || "subtle"));
        } else if ((key === "r" || key === "w") && value !== null) {
          const line = el("div", "fio-value");
          line.append(
            el("span", "", metric === "iops" ? fmtInt(value) : fmt(value, digits)),
            meter(value, maximum, hue(key === "r" ? "cyan" : "green"))
          );
          td.append(line);
        } else {
          td.className = "mono muted";
          td.textContent = (key === "r99" || key === "w99") ? fmt(value, 2, " ms") : text(value);
        }
        tr.append(td);
      }
      body.append(tr);
    });
    thead.append(header);
    table.append(thead, body);
    host.append(table);
    content.replaceChildren(host);
  }

  const regionColors = { APAC: "#58d2ff", US: "#bfa2ff", EU: "#4de896" };
  const hubs = rows(net.hubs).map(hub => {
    const country = String(hub.hub).match(/\(([A-Z]{2})\)/)?.[1];
    return { hub, region: settings.regions[country] };
  });
  const riskSources = rows(ip.risk_sources);
  const probes = new Map(rows(ip.probes).map(row => [row.service, row]));

  function renderNet() {
    const host = $("#net-content");
    if (!hubs.length && !rows(net.downloads).length && !riskSources.length && !probes.size && !Object.keys(ip).length) {
      host.replaceChildren(empty());
      return;
    }
    const left = el("div"), right = el("div"), netList = el("div", "net-list");
    const filters = el("div", "chips"), controls = el("div", "subheading");
    const maximum = hubs.reduce((max, { hub }) => Math.max(max, num(hub.max), num(hub.avg)), 1);
    const drawHubs = () => {
      const visible = hubs.filter(h => region === "All" || h.region === region);
      netList.replaceChildren();
      if (!visible.length) netList.append(empty());
      visible.forEach(({ hub, region: reg }) => {
        const line = el("div", "rtt-line");
        const color = regionColors[reg] || svgMuted;
        const a = num(hub.min), b = num(hub.avg), c = num(hub.max), loss = num(hub.loss);
        const [minX, avgX, maxX] = [a, b, c].map(v => 5 + ratio(v, maximum) * 150);
        const graphic = svg("svg", { viewBox: "0 0 160 16", preserveAspectRatio: "none", "aria-hidden": "true" });
        graphic.append(svg("line", { x1: 5, x2: 155, y1: 8, y2: 8, stroke: svgGrid, "stroke-width": 2 }));
        if (b !== null && b >= 0) {
          if (a !== null && c !== null && a >= 0 && c >= 0) {
            graphic.append(svg("line", { x1: minX, x2: maxX, y1: 8, y2: 8, stroke: color, "stroke-width": 2.4 }));
            for (const x of [minX, maxX]) graphic.append(svg("line", { x1: x, x2: x, y1: 4, y2: 12, stroke: color }));
          }
          graphic.append(svg("circle", { cx: avgX, cy: 8, r: 3.5, fill: color }));
        }
        const hubBox = el("span", "rtt-hub");
        const dot = el("span", "rtt-dot"); dot.style.background = color;
        hubBox.append(dot, el("span", "", text(hub.hub)));
        const valBox = el("span", "rtt-val mono");
        valBox.append(el("span", "", b === null ? "—" : b < 0 ? L.timeout : [a, b, c].map(v => fmt(v)).join(" / ")));
        if (loss !== null && loss > 0) valBox.append(pill(fmt(loss, 0, "%"), "rose"));
        line.append(hubBox, graphic, valBox);
        netList.append(line);
      });
    };
    const regions = [["All", L.all], ...Object.keys(regionColors).map(value => [value, value])];
    choose(filters, regions, region, value => {
      region = value;
      $$(".chip", filters).forEach((button, i) => button.setAttribute("aria-pressed", regions[i][0] === region));
      drawHubs();
    });
    controls.append(el("h3", "", L.rtt + " · ms"), filters);
    left.append(controls, netList);
    drawHubs();

    const downloads = el("div", "downloads");
    rows(net.downloads).forEach(row => {
      const card = el("article", "inset");
      card.append(
        el("h3", "", text(row.name)),
        el("span", "value", fmt(row.mbs, 2, " MB/s")),
        el("p", "", fmt(row.mbps, 1, " Mbps"))
      );
      downloads.append(card);
    });
    const dlHead = el("div", "subheading home-section");
    dlHead.append(el("h3", "", L.download));
    left.append(dlHead, downloads.children.length ? downloads : empty());

    // Right Column: IP Profile + Multi-API Risk + 3-State Platform Access
    if (Object.keys(ip).length) {
      const im = obj(ip.meta);
      const profileBox = el("div", "ip-profile");
      const topTags = el("div", "ip-profile-top");
      topTags.append(el("h3", "", L.ipProfile));
      if (ip.ip_family) topTags.append(pill(ip.ip_family, "cyan"));
      if (ip.network_mode || ip.nat_detected) topTags.append(pill(ip.network_mode || "NAT", ip.nat_detected ? "violet" : "cyan"));
      if (ip.type_consensus && L.consensus[ip.type_consensus]) {
        const cTone = ip.type_consensus === "residential" ? "green" : ip.type_consensus === "mixed" ? "amber" : "violet";
        topTags.append(pill(L.consensus[ip.type_consensus], cTone));
      }
      profileBox.append(topTags);
      const metaGrid = el("div", "ip-profile-meta");
      const asnLine = el("div");
      asnLine.append(el("b", "mono", text(im.asn)), document.createTextNode(" · " + text(im.org) + " · " + text(im.location)));
      metaGrid.append(asnLine);
      if (im.native_type || im.hosting) {
        metaGrid.append(el("div", "", [im.native_type, im.hosting ? "ip-api: " + im.hosting : ""].filter(Boolean).join(" · ")));
      }
      if (im.ping0_geo && im.ping0_geo !== "N/A") {
        metaGrid.append(el("div", "", "ping0.cc · " + text(im.ping0_geo)));
      }
      if (ip.nat_detected === true) metaGrid.append(el("div", "dim", L.natNote));
      if (Array.isArray(ip.dnsbl_skipped) && ip.dnsbl_skipped.length) {
        metaGrid.append(el("div", "dim", `DNSBL (${L.dnsblChecked} ${ip.dnsbl_checked ?? 0}/${ip.dnsbl_total ?? 3} · ${L.dnsblSkipped}: ${ip.dnsbl_skipped.join(", ")})`));
      }
      profileBox.append(metaGrid);
      right.append(profileBox);
    }

    const riskHead = el("div", "subheading");
    riskHead.append(el("h3", "", L.risk));
    right.append(riskHead);
    if (riskSources.length) {
      const rList = el("div", "risk-list");
      for (const source of riskSources) {
        const r = el("div", "risk-row"), value = num(source.score);
        const color = value > 55 ? "rose" : value > 25 ? "amber" : "green";
        const rawStr = source.raw !== undefined && source.raw !== null ? String(source.raw).trim() : "";
        const valStr = fmt(value, 0, "");
        const displayRaw = !rawStr || rawStr === valStr
          ? valStr
          : rawStr.startsWith(valStr + " ") || rawStr.startsWith(valStr + "(")
            ? rawStr
            : valStr + " · " + rawStr;
        const reading = el("span", "mono", displayRaw);
        r.append(el("span", "", text(source.api)), meter(value, 100, hue(color)), reading);
        rList.append(r);
      }
      right.append(rList);
    } else right.append(empty());

    const unlockHead = el("div", "subheading home-section");
    unlockHead.append(el("h3", "", L.unlock));
    if (num(ip.denial_pct) !== null) {
      const dTone = ip.risk === "high" ? "rose" : ip.risk === "mid" ? "amber" : "green";
      unlockHead.append(pill(L.denialRisk + " " + fmt(ip.denial_pct, 1, "%"), dTone));
    }
    right.append(unlockHead);

    if (probes.size) {
      let cPass = 0, cRest = 0, cDeny = 0;
      const grid = el("div", "unlock-grid");
      const svcList = Array.from(probes.keys());
      for (const service of svcList) {
        const probe = probes.get(service);
        const st = probeState(probe);
        if (st.state === "pass") cPass++;
        else if (st.state === "restricted") cRest++;
        else if (st.state === "denied") cDeny++;
        const card = el("div", "probe-card " + st.state);
        const nameSpan = el("span", "probe-name");
        nameSpan.append(el("span", "probe-mark", st.mark), document.createTextNode(service));
        const detSpan = el("span", "probe-detail", st.detail || "—");
        card.title = service + " · " + (st.detail || st.state) + (probe?.code ? " (HTTP " + probe.code + ")" : "");
        card.append(nameSpan, detSpan);
        grid.append(card);
      }
      const sumBar = el("div", "unlock-summary");
      sumBar.append(
        pill((cPass + cRest / 2).toFixed(1) + "/" + probes.size, "cyan"),
        pill("✔ " + L.pass + " " + cPass, "green"),
        ...(cRest > 0 ? [pill("◐ " + L.restricted + " " + cRest, "amber")] : []),
        pill("✘ " + L.deny + " " + cDeny, cDeny > 0 ? "rose" : "subtle")
      );
      right.append(sumBar, grid);
    } else right.append(empty());

    host.replaceChildren(left, right);
  }

  function renderMeta() {
    const host = $("#meta-content");
    const hasTiming = Object.values(phaseTimings).some(v => num(v) > 0);
    if (!Object.keys(metadata).length && !Object.keys(life).length && !hasTiming) {
      host.replaceChildren(empty());
      return;
    }
    const leftCol = el("div", "meta-col");
    const barsWrap = el("div");
    barsWrap.append(el("h3", "subheading", L.metaRate));
    const bars = el("div", "meta-bars");
    const metrics = [["create", "create_fps"], ["stat", "stat_fps"], ["readOp", "read_fps"], ["unlink", "delete_fps"]];
    const max = Math.max(1, ...metrics.map(([, key]) => num(metadata[key])));
    if (Object.keys(metadata).length) {
      for (const [label, key] of metrics) {
        const line = el("div"), title = el("div", "metric-title");
        title.append(el("span", "", L[label]), el("b", "mono", fmtInt(metadata[key], " f/s")));
        line.append(title, meter(num(metadata[key]), max, hue("green")));
        bars.append(line);
      }
    } else bars.append(empty());
    barsWrap.append(bars);
    leftCol.append(barsWrap);

    if (hasTiming) {
      const tBox = el("div", "timing-box");
      const tHead = el("div", "subheading");
      tHead.style.marginBottom = "0";
      tHead.append(el("h3", "", L.phaseTiming));
      if (num(etaAcc.estimated_min) !== null && num(etaAcc.actual_min) !== null) {
        const dp = num(etaAcc.delta_pct);
        tHead.append(pill(
          `${L.etaEst} ${fmt(etaAcc.estimated_min, 1, "m")} → ${fmt(etaAcc.actual_min, 1, "m")}` +
          (dp !== null ? ` (${dp > 0 ? "+" : ""}${fmt(dp, 1, "%")})` : ""),
          dp !== null && Math.abs(dp) <= 20 ? "green" : "cyan"
        ));
      }
      tBox.append(tHead);
      const colors = {
        matrix: "#58d2ff", prod: "#38bdf8", concurrency: "#60a5fa",
        sustained_a: "#4de896", sustained_b: "#bfa2ff",
        geekbench: "#f8be56", network: "#2dd4bf", ip_quality: "#34d399",
        meta: "#a78bfa", ioping: "#818cf8", topo: "#64748b", cleanup: "#475569"
      };
      const entries = Object.entries(phaseTimings)
        .map(([k, v]) => [k, num(v)])
        .filter(([, v]) => v !== null && v > 0.2);
      const totalS = entries.reduce((a, [, v]) => a + v, 0) || 1;
      const bar = el("div", "timing-bar");
      const legend = el("div", "timing-legend mono");
      for (const [k, v] of entries) {
        const seg = el("span", "timing-seg");
        seg.style.width = (v * 100 / totalS) + "%";
        seg.style.background = colors[k] || "#64748b";
        const lbl = L.phaseLabels[k] || k;
        seg.title = lbl + ": " + fmtDurSec(v);
        bar.append(seg);
        const item = el("span", "timing-item");
        const sw = el("span", "timing-swatch"); sw.style.background = colors[k] || "#64748b";
        item.append(sw, document.createTextNode(lbl + " " + fmtDurSec(v)));
        legend.append(item);
      }
      tBox.append(bar, legend);
      leftCol.append(tBox);
    }

    const boxes = el("div", "lifetime");
    if (Object.keys(life).length) {
      const smart = el("article", "inset"), ext4 = el("article", "inset");
      smart.append(
        el("h3", "", "SMART"),
        el("p", "", text(life.smart_raw_status)),
        el("p", "mono", L.power + " · " + fmtInt(life.smart_power_on_hours, " h"))
      );
      ext4.append(el("h3", "", L.ext4));
      for (const [label, key] of [["created", "fs_created"], ["mounts", "mount_count"], ["lifetime", "lifetime_writes"]]) {
        ext4.append(el("p", "", L[label] + " · " + text(life[key])));
      }
      boxes.append(smart, ext4);
    } else boxes.append(empty());
    host.replaceChildren(leftCol, boxes);
  }

  function download(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = el("a");
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }

  async function save(format) {
    const key = mode === 2 ? settings.pages[page] : "card";
    const filename = "diskquality_" + settings.rid + "_" + key;
    if (format === "json") {
      download(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }), "diskquality_" + settings.rid + ".json");
      return;
    }
    const vector = $("#art-" + key).content.querySelector("svg");
    const bytes = new Blob([new XMLSerializer().serializeToString(vector)], { type: "image/svg+xml;charset=utf-8" });
    if (format === "svg") {
      download(bytes, filename + ".svg");
      return;
    }
    const image = new Image(), url = URL.createObjectURL(bytes);
    try {
      image.src = url;
      await image.decode();
      const canvas = el("canvas");
      canvas.width = 2 * Number(vector.getAttribute("width"));
      canvas.height = 2 * Number(vector.getAttribute("height"));
      canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
      const png = await new Promise(resolve => canvas.toBlob(resolve, "image/png"));
      if (!png) throw new Error("Canvas export failed");
      download(png, filename + "@2x.png");
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  modeButtons.forEach((button, index) => button.addEventListener("click", () => showMode(index)));
  tabs.forEach((button, index) => button.addEventListener("click", () => goPage(index)));
  $("#terminal-prev").addEventListener("click", () => goPage(page - 1));
  $("#terminal-next").addEventListener("click", () => goPage(page + 1));
  $$(".viewport").forEach(box => box.addEventListener("pointermove", event => {
    const rect = box.getBoundingClientRect();
    box.style.setProperty("--mx", event.clientX - rect.left + "px");
    box.style.setProperty("--my", event.clientY - rect.top + "px");
  }));
  document.addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.defaultPrevented ||
        event.target.matches("input,textarea,select,[contenteditable]")) return;
    if (event.key.toLowerCase() === "v") {
      showMode(mode + 1);
    } else if (/^[1-6]$/.test(event.key)) {
      goPage(Number(event.key) - 1);
      showMode(2);
    } else if (mode === 2 && (event.key === "ArrowLeft" || event.key === "ArrowRight")) {
      goPage(page + (event.key === "ArrowLeft" ? -1 : 1));
    } else return;
    event.preventDefault();
  });
  $$("[data-action]").forEach(button => button.addEventListener("click", async () => {
    const kind = button.dataset.action;
    const exporting = ["svg", "png", "json"].includes(kind);
    try {
      if (exporting) {
        await save(kind);
        toast(L.exported + " · " + kind.toUpperCase());
      } else {
        toast(await copyToClipboard(settings.exports[kind]) ? L.copied + " · " + L[kind] : L.copyFailed);
      }
    } catch {
      toast(exporting ? L.exportFailed : L.copyFailed);
    }
  }));

  bindLanguage(() => {
    $("#retention").textContent = settings.ttl === null ? L.persist : L.ttl.replace("{n}", settings.ttl);
    tabs.forEach((button, index) => { button.textContent = L.tabs[index]; });
    renderKpis();
    renderHighlights();
    renderRadar();
    renderEndurance();
    renderFio();
    renderNet();
    renderMeta();
  });
  showMode(0);
}

if (settings.data) initReport();
else initHome();
