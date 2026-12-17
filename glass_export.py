# SPDX-License-Identifier: AGPL-3.0-only
"""Script-free, self-contained pictures for forum posts and offline report downloads."""

import html
import unicodedata

INK = "#122145"
BLUE = "#204fd4"
MUTED = "#415879"
TEAL = "#007d85"
PAGES = {
    "overview": "性能概览",
    "fio": "FIO 明细",
    "sustained": "持久压测",
    "device": "系统配置",
    "network": "网络质量",
    "ip": "IP 质量",
}


def val(v):
    return "—" if v is None or v == "" else str(v)


def number(core, value, digits=0, suffix=""):
    n = core._num(value)
    return "—" if n is None else f"{n:,.{digits}f}{suffix}"


def span(text):
    return sum(1 if unicodedata.east_asian_width(c) in "WF" else 0.61 for c in text)


def lines(text, size, width):
    line = ""
    used = 0
    for ch in val(text):
        w = span(ch) * size
        if used + w > width and line:
            yield line
            line, used = "", 0
        line += ch
        used += w
    yield line


class Picture:
    def __init__(self, runtime, data, key):
        self.core = runtime.core
        self.data = data
        self.key = key
        self.art = runtime.glass_body
        self.body = []
        self.y = 96
        self.ip = data["topology"].get("masked_ip")
        self.add = self.body.append
        self.add(
            '<g transform="translate(40 32) scale(1.05)" fill="#235bee">'
            + self.art.split('<svg viewBox="0 0 32 32"', 1)[1].split(">", 1)[1].split("</svg>", 1)[0]
            + "</g>"
        )
        self.text(83, 58, "DiskQuality", 27, INK, bold=True, sans=True)
        self.text(288, 57, PAGES[key], 23, MUTED)
        if data.get("sample_preview"):
            self.text(480, 57, "示例数据", 21, BLUE)
        self.text(921, 57, self.ip, 22, BLUE, "end", maxw=300)
        self.add('<path d="M40 80H920" stroke="#bfd3ef"/>')

    def text(self, x, y, value, size=22, color=INK, anchor="start", bold=False, maxw=None, sans=False):
        s = val(value)
        weight = ' font-weight="700"' if bold else ""
        family = ' font-family="Arial,sans-serif"' if sans else ""
        fit = f' textLength="{maxw}" lengthAdjust="spacingAndGlyphs"' if maxw and span(s) * size > maxw else ""
        self.add(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}"'
            f"{weight}{family}{fit}>{html.escape(s)}</text>"
        )

    def rect(self, x, y, w, h, color="url(#pane)", r=22, border=True):
        edge = ' stroke="#fff" stroke-width="1.6"' if border else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"{edge}/>')

    def block(self, title, labels, rows, widths=None):
        if not rows:
            return
        widths = widths or [246, 594]
        assert sum(widths) == 840
        size = 21 if len(widths) > 4 else 22
        laid_out = []
        for row in rows:
            cells = [list(lines(v, size, w - 12)) for v, w in zip(row, widths)]
            laid_out.append((cells, max(len(c) for c in cells) * 28 + 17))
        y = self.y
        height = (121 if labels else 76) + sum(h for _, h in laid_out)
        self.rect(32, y, 896, height)
        self.text(59, y + 43, title, 26, INK, bold=True)
        y += 61
        if labels:
            self.rect(49, y, 862, 42, "#dfebff", 12, False)
            x = 60
            for k, (label, w) in enumerate(zip(labels, widths)):
                self.text(
                    x if k == 0 else x + w - 4, y + 28, label, 19, BLUE, "start" if k == 0 else "end", maxw=w - 9
                )
                x += w
            y += 45
        for j, (cells, h) in enumerate(laid_out):
            if j:
                self.add(f'<path d="M60 {y}h840" stroke="#d7e4f6"/>')
            x = 60
            for k, (cell, w) in enumerate(zip(cells, widths)):
                right = bool(labels) and k > 0
                for l, part in enumerate(cell):
                    color = MUTED if k == 0 and not labels else INK
                    if labels and k == 1:
                        color = TEAL if part in ("写入", "放行") else BLUE
                    self.text(
                        x + w - 4 if right else x,
                        y + 30 + l * 28,
                        part,
                        size,
                        color,
                        "end" if right else "start",
                        maxw=w - 8,
                    )
                x += w
            y += h
        self.y += height + 18

    def facts(self, title, pairs):
        self.block(title, None, [(k, v) for k, v in pairs if v not in (None, "", "—", "N/A")])

    def stats(self, y, metrics, big=False):
        self.rect(32, y, 896, 115 if big else 103)
        for k, (title, value, unit) in enumerate(metrics):
            x = 144 + k * 224
            if k:
                self.add(f'<path d="M{x-112} {y+23}v61" stroke="#bed4f5"/>')
            self.text(x, y + 37, title, 20, MUTED, "middle", maxw=207)
            self.text(x, y + 83 if big else y + 77, value, 35 if big else 29, BLUE, "middle", True, 198)
            if unit:
                self.text(x, y + 105, unit, 16, MUTED, "middle")

    def overview(self):
        c, d = self.core, self.data
        h, p, s = d["topology"], d.get("plan") or {}, d.get("disk_score") or {}
        u = c._module(d, "sustained") or {}
        host = [
            str(h.get("virt") or "").split(" ")[0].upper(),
            h.get("effective_media"),
            number(c, p.get("disk_total_gb"), 1, " GB"),
        ]
        self.text(52, 136, "  ·  ".join(str(x) for x in host if x and x != "—"), 23, MUTED, maxw=410)
        score = number(c, s.get("score"), 1)
        self.text(43, 258, score, min(123, 452 // len(score)), BLUE, bold=True, maxw=269)
        self.text(331, 214, "/ 100", 36, BLUE)
        self.text(331, 249, "硬盘综合评分", 21, MUTED)
        file_size = p.get("stress_effective_gb", p.get("stress_file_gb"))
        if u and c._num(file_size) is not None:
            self.text(51, 303, "压测文件 " + number(c, file_size, 2, " GB"), 22, MUTED, maxw=406)
        art = self.art.split('<div class="dq-sketch"', 1)[1].split("<svg ", 1)[1].split("</svg>", 1)[0]
        self.add('<svg x="449" y="58" width="501" height="282" ' + art + "</svg>")
        matrix = {r["name"]: r for r in c._fio_rows(c._module(d, "matrix"))}
        metrics = []
        for title, job, field, unit in [
            ("顺序读取", "SEQ1M_R_Q32", "r_bw_mbs", "MB/s"),
            ("顺序写入", "SEQ1M_W_Q32", "w_bw_mbs", "MB/s"),
            ("4K 随机读取", "RND4K_R_Q64", "r_iops", "IOPS"),
            ("4K 随机写入", "RND4K_W_Q64", "w_iops", "IOPS"),
        ]:
            metrics.append((title, number(c, matrix.get(job, {}).get(field), int(unit == "MB/s")), unit))
        self.stats(342, metrics, True)
        self.rect(32, 477, 404, 343)
        self.text(58, 523, "分项评分", 26, bold=True)
        self.text(409, 522, "满分 100", 18, MUTED, "end")
        for j, (key, title) in enumerate(
            zip(
                ("s_seq", "s_4k", "s_conc", "s_meta", "s_lat", "s_sust"),
                ("顺序读写", "4K 随机", "高并发", "元数据", "访问延迟", "持续写入"),
            )
        ):
            y = 568 + 43 * j
            self.text(58, y, title, 21)
            self.rect(165, y - 13, 184, 10, "#dce8fa", 5, False)
            width = 1.84 * min(100, max(0, c._num(s.get(key)) or 0))
            self.rect(165, y - 13, round(width, 1), 10, "url(#line)", 5, False)
            self.text(409, y, number(c, s.get(key)), 22, BLUE, "end", True, 54)
        self.rect(454, 477, 474, 343)
        self.text(481, 523, "持久压测", 26, bold=True)
        self.text(901, 522, "写入速度 · MB/s", 18, MUTED, "end")
        points = u.get("timeline") or []
        if points:
            for x, name, color in [(483, "顺序写入", BLUE), (623, "随机混合", TEAL)]:
                self.rect(x, 551, 12, 12, color, 4, False)
                self.text(x + 20, 564, name, 18, MUTED)
            for y in range(600, 761, 40):
                self.add(f'<path d="M480 {y}H901" stroke="#cddff4" stroke-dasharray="5 5"/>')
            peak = max([0.001] + [c._num(r.get("w_mb")) or 0 for r in points])
            step = 420 / len(points)
            for j, r in enumerate(points):
                v = c._num(r.get("w_mb"))
                x = 481 + step * (j + 0.5)
                height = round(max(0, (v or 0) / peak) * 142, 1)
                seq = c._sequential(r, p)
                bw = min(42, step * 0.66)
                if v is not None:
                    self.rect(
                        round(x - bw / 2, 1),
                        760 - height,
                        round(bw, 2),
                        height,
                        "url(#speed)" if seq else "url(#mixed)",
                        6,
                        False,
                    )
                if len(points) <= 8:
                    self.text(round(x), 751 - height, number(c, v, 1), 18, INK, "middle", True, step - 4)
                if len(points) <= 10 or j in (0, len(points) - 1):
                    self.text(
                        round(x) if len(points) <= 10 else (502 if not j else 877),
                        791,
                        r.get("min", j + 1),
                        18,
                        MUTED,
                        "middle",
                        maxw=43,
                    )
        else:
            self.text(691, 670, "暂无采样", 22, MUTED, "middle")
        seq = u.get("seq_write") or {}
        self.stats(
            839,
            [
                ("稳态写入保留率", number(c, (u.get("summary") or {}).get("retention_pct"), 1, "%"), ""),
                ("持续顺写均速", number(c, seq.get("w_bw_mbs"), 1, " MB/s"), ""),
                ("持续顺写 P99", number(c, seq.get("w_p99_ms"), 1, " ms"), ""),
                ("超售指数", number(c, (d.get("overselling") or {}).get("score"), 1), ""),
            ],
        )
        self.y = 961

    def finish(self):
        if self.y == 96:
            return None
        height = self.y + 54
        d = self.data
        self.text(
            46, self.y + 21, "DiskQuality  " + str(d.get("version") or "").split(" ")[0], 18, MUTED, maxw=300
        )
        stamp = str(d.get("report_time") or "").replace(" (Taipei Time)", " UTC+8")
        self.text(915, self.y + 21, stamp, 18, MUTED, "end", maxw=490)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
            f'viewBox="0 0 960 {height}" font-family="WenKai,Microsoft YaHei,sans-serif">'
            f"<title>DiskQuality · {PAGES[self.key]}</title>"
            '<defs><linearGradient id="glass" x2="1" y2="1">'
            '<stop stop-color="#f8fcff"/><stop offset=".47" stop-color="#deedff"/>'
            '<stop offset=".83" stop-color="#e6e9ff"/><stop offset="1" stop-color="#d5f7ff"/>'
            '</linearGradient><radialGradient id="halo"><stop stop-color="#a1c9ff"/>'
            '<stop offset="1" stop-color="#b1d6ff" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="pane" x2="1" y2="1"><stop stop-color="#fff" stop-opacity=".96"/>'
            '<stop offset="1" stop-color="#f6fbff" stop-opacity=".64"/></linearGradient>'
            '<linearGradient id="line"><stop stop-color="#77baff"/><stop offset="1" stop-color="#225bf0"/></linearGradient>'
            '<linearGradient id="speed" x2="0" y2="1"><stop stop-color="#72aeff"/><stop offset="1" stop-color="#2158ea"/></linearGradient>'
            '<linearGradient id="mixed" x2="0" y2="1"><stop stop-color="#52d9d3"/><stop offset="1" stop-color="#07a3ae"/></linearGradient>'
            '</defs><rect width="100%" height="100%" rx="32" fill="url(#glass)"/>'
            '<ellipse cx="695" cy="254" rx="330" ry="248" opacity=".56" fill="url(#halo)"/>'
            + "".join(self.body)
            + "</svg>"
        )


def render(runtime, data, key, *, legacy=None):
    pic = Picture(runtime, data, key)
    c = runtime.core
    h, p = data["topology"], data.get("plan") or {}
    n = lambda v, digits=0, suffix="": number(c, v, digits, suffix)
    module = lambda k, flag=None: c._module(data, k, flag) or {}
    boolean = lambda v: ("是" if v else "否") if v is not None else None

    def jobs(title, items):
        rows = []
        for job in items:
            if not job:
                continue
            name = job.get("name")
            label = {"SUSTAINED_50PCT_SEQ_W": "顺序写入", "SUSTAINED_50PCT_MIX": "随机混合"}.get(
                name, c._fio_label(name, False)
            )
            if job.get("error"):
                rows.append([label, "未完成", "—", "—", "—", "—"])
                continue
            for prefix, direction in [("r", "读取"), ("w", "写入")]:
                rate, ops = job.get(prefix + "_bw_mbs"), job.get(prefix + "_iops")
                if (c._num(rate) or 0) > 0 or (c._num(ops) or 0) > 0:
                    rows.append(
                        [
                            label,
                            direction,
                            n(rate, 2),
                            n(ops, 1),
                            n(job.get(prefix + "_p95_ms"), 2),
                            n(job.get(prefix + "_p99_ms"), 2),
                        ]
                    )
        pic.block(title, ["负载", "方向", "MB/s", "IOPS", "P95 ms", "P99 ms"], rows, [246, 86, 138, 140, 115, 115])

    if key == "overview":
        pic.overview()
    elif key == "fio":
        rows = c._rows(c._module(data, "matrix"))
        jobs("顺序读写", [r for r in rows if not str(r.get("name")).startswith("RND")])
        jobs("随机读写", [r for r in rows if str(r.get("name")).startswith("RND")])
        jobs("生产负载", c._rows(c._module(data, "production", "prod")))
        jobs("PT 与备份", c._rows(c._module(data, "concurrency")))
        a, m = module("ioping"), module("metadata", "meta")
        pic.facts(
            "访问延迟 · 最小 / 平均 / 最大 / 标准差",
            [
                ("寻址", a.get("direct_seek")),
                ("缓存读取", a.get("cached_read")),
                ("同步写入", a.get("sync_write")),
            ],
        )
        pic.facts(
            "元数据",
            [("文件数", n(m.get("files")))]
            + [(k, n(m.get(k + "_fps"), 1, " 文件/秒")) for k in ("create", "stat", "read", "delete")],
        )
    elif key == "sustained":
        u = module("sustained")
        if u:
            s = u.get("summary") or {}
            pic.facts(
                "持续写入",
                [
                    ("顺写工作集", n(p.get("stress_effective_gb", p.get("stress_file_gb")), 2, " GB")),
                    ("混合工作集", n(p.get("phase_b_size_gb"), 2, " GB")),
                    ("顺写计划", n(p.get("sustained_seq_sec"), 0, " s")),
                    ("混合计划", n(p.get("sustained_mix_sec"), 0, " s")),
                    ("初始写入", n(s.get("initial_w_mb"), 2, " MB/s")),
                    ("稳态写入", n(s.get("steady_w_mb"), 2, " MB/s")),
                    ("稳态写入保留率", n(s.get("retention_pct"), 1, "%")),
                ],
            )
            jobs("负载均值与延迟", [u.get("seq_write"), u.get("rand_mixed")])
            rows = []
            for j, r in enumerate(u.get("timeline") or []):
                duration = c._num(r.get("sample_seconds"))
                name = "顺写" if c._sequential(r, p) else "混合"
                if duration is not None and duration < 59.9:
                    name += f" {duration:g}s"
                rows.append(
                    [
                        r.get("min", j + 1),
                        name,
                        n(r.get("r_mb"), 2),
                        n(r.get("w_mb"), 2),
                        n(r.get("w_await"), 2),
                        n(r.get("util"), 1, "%"),
                    ]
                )
            pic.block(
                "分段采样",
                ["序号", "阶段", "读 MB/s", "写 MB/s", "写等待 ms", "利用率"],
                rows,
                [77, 163, 150, 150, 159, 141],
            )
    elif key == "device":
        g, l = data.get("geekbench") or {}, module("lifetime", "meta")
        if legacy == "meta":
            m = module("metadata", "meta")
            pic.facts("元数据", [("文件数", n(m.get("files")))]
                      + [(k, n(m.get(k + "_fps"), 1, " 文件/秒")) for k in ("create", "stat", "read", "delete")])
        pic.facts(
            "主机环境",
            [
                ("处理器", h.get("cpu_model")),
                ("逻辑核心", h.get("cpu_cores")),
                ("架构", h.get("arch")),
                ("频率", h.get("cpu_mhz")),
                ("虚拟化", h.get("virt")),
                ("系统与内核", h.get("os")),
                ("内存", h.get("mem")),
                ("交换空间", h.get("swap")),
                ("负载", h.get("loadavg")),
            ],
        )
        pic.facts(
            g.get("version") or "Geekbench", [("单核", n(g.get("single_core"))), ("多核", n(g.get("multi_core")))]
        )
        pic.facts(
            "磁盘设备",
            [
                ("型号", h.get("disk_model")),
                ("设备", h.get("mount_dev")),
                ("文件系统", h.get("fs_type")),
                ("识别介质", h.get("effective_media")),
                ("总容量", n(p.get("disk_total_gb"), 2, " GB")),
                ("已用容量", n(p.get("disk_used_gb"), 2, " GB")),
                ("可用容量", n(p.get("disk_avail_gb"), 2, " GB")),
                ("预读", n(h.get("read_ahead_kb"), 0, " KB")),
                ("扇区", h.get("sector")),
                ("调度器", h.get("scheduler")),
                ("写缓存", h.get("write_cache")),
                ("TRIM", boolean(h.get("trim_supported"))),
                ("文件系统创建时间", l.get("fs_created")),
                ("挂载次数", l.get("mount_count")),
                ("累计写入", l.get("lifetime_writes")),
                ("SMART 可用", boolean(l.get("smart_available"))),
                ("通电时间", n(l.get("smart_power_on_hours"), 0, " h")),
            ],
        )
        pic.facts(
            "测试条件",
            [
                ("引擎", p.get("ioengine")),
                ("Direct I/O", p.get("direct")),
                ("矩阵文件", n(p.get("matrix_file_gb"), 2, " GB") if module("matrix") else None),
                ("预算", n(p.get("budget_total_min"), 2, " 分钟")),
                ("实测用时", n(data.get("elapsed_min"), 2, " 分钟")),
            ],
        )
    elif key == "network":
        net = module("network")
        rows = []
        for r in net.get("hubs") or []:
            latency = [n(r.get(k), 1) if (c._num(r.get(k)) or 0) >= 0 else "—" for k in ("avg", "min", "max")]
            rows.append([r.get("hub"), *latency, n(r.get("loss"), 1, "%")])
        pic.block(
            "节点延迟 · TCP", ["节点", "平均 ms", "最低 ms", "最高 ms", "丢包"], rows, [300, 140, 140, 140, 120]
        )
        pic.block(
            "下载测速",
            ["节点", "MB/s", "Mbps"],
            [[r.get("name"), n(r.get("mbs"), 2), n(r.get("mbps"), 1)] for r in net.get("downloads") or []],
            [400, 220, 220],
        )
    elif key == "ip":
        i = module("ip_quality")
        meta = i.get("meta") or {}
        ratio = lambda a, b: f"{a} / {b}" if a is not None and (c._num(b) or 0) > 0 else None
        pic.facts(
            "IP 与平台检测",
            [
                ("网络", i.get("network_mode")),
                ("协议", i.get("ip_family")),
                ("ASN", meta.get("asn")),
                ("运营商", meta.get("org")),
                ("位置", meta.get("location")),
                ("类型", meta.get("native_type")),
                ("IP 风控指数", n(i.get("composite_risk"), 1)),
                ("平台放行", ratio(i.get("passed_count"), i.get("total_probes"))),
                ("平台受限", i.get("restricted_count")),
                ("平台拒绝", i.get("denied_count")),
                ("平台加权分", i.get("unlock_score_display")),
                ("DNSBL 命中", ratio(len(i.get("dnsbl_hits") or []), i.get("dnsbl_checked"))),
                ("命中项", "、".join(i.get("dnsbl_hits") or [])),
                ("跳过项", "、".join(i.get("dnsbl_skipped") or [])),
                ("端口 25 开放", boolean(i.get("port25_open"))),
            ],
        )
        state = {"pass": "放行", "restricted": "受限", "denied": "拒绝"}
        pic.block(
            "平台明细",
            ["平台", "状态", "区域", "HTTP"],
            [
                [r.get("service"), state.get(c._platform_state(r)), r.get("region"), r.get("code")]
                for r in i.get("probes") or []
            ],
            [345, 165, 165, 165],
        )
        pic.block(
            "检测来源",
            ["来源", "分值"],
            [[r.get("api"), r.get("score")] for r in i.get("risk_sources") or []],
            [560, 280],
        )
    return pic.finish()


def with_font(svg, css):
    # Reuse the bundled typeface and its license without embedding the rest of the app.
    font = css.split("@font-face", 1)[0] + "@font-face" + css.split("@font-face", 1)[1].split("}", 1)[0] + "}"
    return svg.replace(
        "<defs>", "<defs><style>" + html.escape(font.replace("LXGW WenKai", "WenKai"), quote=False) + "</style>", 1
    )
