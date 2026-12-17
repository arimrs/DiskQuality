#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 arimrs — Strictly GNU AGPLv3-only; no relicensing permitted.
"""
DiskQuality v1.2.0 — Bilingual Objective VPS Disk, Concurrency, Global Network & IP Quality Suite
- Tailored for PT / Storage / Backup VPS evaluation (pure objective data, zero subjective advice)
- Adaptive 50% capacity / 10-minute default disk budget with free-space safeguards
- Live visual progress bar, thorough pre/post environment cleanup, and friendly kaomoji UX
- Interactive module selection: skipped modules render as bold red "？？？" (zh) / "???" (en)
- Supports paginated web cards, full panorama SVG/PNG, NodeSeek multi-tab, and standard Markdown
"""

import os
import errno
import ipaddress
import itertools
import mmap
import re
import sys
import json
import html
import http.client
import math
import time
import random
import signal
import atexit
import shlex
import socket
import shutil
import argparse
import subprocess
import threading
import tarfile
import unicodedata
import urllib.parse
import urllib.request
from decimal import Decimal, ROUND_HALF_UP
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from pathlib import Path
from statistics import median

VERSION = "v1.2.0 (2026.12.17)"
DEFAULT_SITE_URL = os.environ.get("DQ_SITE_URL", "https://test.sakurado.top")

TOOL_CREDITS = [
    ("fio", "https://github.com/axboe/fio"),
    ("ioping", "https://github.com/koct9i/ioping"),
    ("Geekbench 5/6", "https://www.geekbench.com"),
    ("sysstat / iostat", "https://github.com/sysstat/sysstat"),
    ("smartmontools", "https://www.smartmontools.org"),
    ("e2fsprogs / tune2fs", "https://e2fsprogs.sourceforge.net"),
    ("curl", "https://curl.se"),
    ("IPPure", "https://ippure.com"),
    ("IP2Location", "https://www.ip2location.io"),
    ("ping0.cc", "https://ping0.cc"),
    ("ProxyCheck / Scamalytics", "https://proxycheck.io"),
    ("Cloudflare Speed", "https://speed.cloudflare.com"),
    ("CacheFly", "https://www.cachefly.com"),
    ("NodeQuality", "https://github.com/LloydAsp/NodeQuality"),
    ("HardwareQuality", "https://github.com/xykt/HardwareQuality"),
    ("IPQuality", "https://github.com/xykt/IPQuality"),
]

GLOBAL_TCP_TARGETS = [
    ("Tokyo (JP)",       "speedtest.tyo11.jp.leaseweb.net", 80),
    ("Singapore (SG)",   "sin-speed.hetzner.com", 443),
    ("Hong Kong (HK)",   "speedtest.hkg12.hk.leaseweb.net", 80),
    ("Los Angeles (US)", "speedtest.lax12.us.leaseweb.net", 80),
    ("New York (US)",    "speedtest.nyc1.us.leaseweb.net", 80),
    ("Frankfurt (DE)",   "fsn1-speed.hetzner.com", 443),
    ("London (UK)",      "speedtest.lon12.uk.leaseweb.net", 80),
    ("Amsterdam (NL)",   "speedtest.ams1.nl.leaseweb.net", 80),
]

# Unofficial Python adaptation of Section 5 in https://github.com/xykt/IPQuality
# (c) 2023-2026 xykt, XYCS-1.0. Maintained fork by arimrs, ported 2026-12-14.
UNLOCK_PROBES = [
    ("TikTok", "https://www.tiktok.com/"),
    ("Disney+", "https://disney.api.edge.bamgrid.com/devices"),
    ("Netflix", "https://www.netflix.com/title/"),
    ("YouTube", "https://www.youtube.com/premium"),
    ("AmazonPV", "https://www.primevideo.com/"),
    ("Reddit", "https://www.reddit.com/"),
    ("ChatGPT", "https://api.openai.com/compliance/cookie_requirements"),
    ("Spotify", "https://spclient.wg.spotify.com/signup/public/v1/account"),
    ("Quora", "https://www.quora.com/"),
    ("Claude", "https://api.anthropic.com/v1/messages"),
    ("Gemini", "https://gemini.google.com/"),
    ("Max", "https://www.max.com/"),
    ("DAZN", "https://startup.core.indazn.com/misl/v5/Startup"),
    ("Twitch", "https://www.twitch.tv/"),
]

CHROME_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
}
DNSBL_ZONES = (("Spamhaus", "zen.spamhaus.org"), ("Barracuda", "b.barracudacentral.org"),
               ("SpamCop", "bl.spamcop.net"))
FIO_JOB_COUNTS = {"matrix": 14, "prod": 4, "concurrency": 4}

I18N = {
    "zh": {
        "title": "PT / 大盘 / 备份机 全维度客观测评报告",
        "algo_line": "自适应算法：50% 容量 ({gb} GB) · {mins} 分钟预算",
        "time_ver": "报告时间：{t}  |  脚本版本：{v}",
        "credits_hdr": "致谢与检测工具原站：",
        "s1": "一、操作系统与块设备拓扑",
        "k_virt": "容器/虚拟化：           ", "k_os": "操作系统/内核：         ",
        "k_cpu": "CPU 型号：              ", "cpu_sub": "{cores}核心, {mhz}, 负载 {load}",
        "k_mem": "内存/交换：             ", "mem_val": "内存 {mem} | Swap {swap}",
        "k_disk": "存储介质：              ", "disk_val": "{model}  总容量 {tot}G, 已用 {used}G, 可用 {avail}G",
        "k_dev": "设备属性：              ", "dev_val": "{dev} ({fs}) | ROTA={rota} | 调度={sched}",
        "k_cache": "缓存与对齐：            ", "cache_val": "write_cache={wc} | RA={ra}KB | 扇区={sec} | TRIM={trim}",
        "trim_yes": "支持", "trim_no": "不支持",
        "k_spec": "压测文件规格：          ", "spec_val": "50% 自适应压测文件 = {sgb} GB (短矩阵 {mgb} GB, {ioe} direct={dir})",
        "k_layout": "存储布局：", "k_env": "运行环境：",
        "k_gb": "CPU {ver}：", "k_gb_skip": "CPU 跑分：", "k_gb_url": "跑分详情：",
        "gb_sc": "单核", "gb_mc": "多核",
        "k_oscore": "超售指数(低↓)：",
        "os_sub": "基准: 独服 {media} (0=独服, 100=重度)\n吞吐 {d_bw} | 4K {d_4k} | 尾延迟 {d_lat} | 缓外掉速 {d_drop}",
        "os_t0": "极低/接近独服", "os_t1": "轻度共享", "os_t2": "中度超售", "os_t3": "重度超售",
        "k_dscore": "硬盘综合评分(高↑)：",
        "ds_sub": "顺序 {s_seq} | 4K随机 {s_4k} | 延迟 {s_lat}\n高并发 {s_conc} | 持久稳态 {s_sust} | 元数据 {s_meta}",
        "s2": "二、底层访问与同步延迟基线 (ioping)",
        "k_res": "检测结果：              ",
        "k_seek": "Direct 随机寻道：", "k_cread": "Page Cache 缓存读：", "k_swrite": "同步写 (fsync)：",
        "s3": "三、FIO 合成性能矩阵 (libaio, direct=1)",
        "th_item": "测试项目", "th_r": "读吞吐 / IOPS", "th_w": "写吞吐 / IOPS",
        "s4": "四、生产模型与 fsync 事务刷盘",
        "s5": "五、小量多并发 I/O 压测 (PT 做种 / 校验 / 并发备份)",
        "lbl_r": "读", "lbl_w": "写",
        "s6": "六、{gb}GB (50% 容量) 持久压测与逐分钟 iostat 时序",
        "k_seq": "阶段 A 顺序连续写：     ", "seq_val": "累计写入 {gb} GB | 均速 {bw} MB/s | p99={p99} ms",
        "k_mix": "阶段 B 随机混合重载：   ", "mix_val": "读 {rbw}MB/s({riops}) | 写 {wbw}MB/s({wiops}) | p99={p99}ms",
        "th_min": "分钟", "th_stg": "阶段", "th_rmb": "读MB/s", "th_wmb": "写MB/s",
        "stg_seq": "50%容量顺序写", "stg_mix": "50%容量随机混合", "min_fmt": "第{m:02d}分",
        "s7": "七、国际互联能力与大文件下行吞吐 (PT / 备份拉取)",
        "th_node": "国际节点", "th_rtt": "TCP 延迟 (min/avg/max)", "th_loss": "丢包率",
        "k_dl": "国际大文件实测：        ",
        "s8": "八、IP 质量、平台解锁与被拒绝访问概率",
        "k_asn": "ASN / 归属地：          ", "k_ipattr": "IP 属性与类型：         ",
        "k_ping0": "ping0.cc 归属校验：     ",
        "k_risk": "综合风控(低↓)：",
        "k_risk_src": "风控分项(各API)：",
        "k_dnsbl": "黑名单(DNSBL)：",
        "k_p25": "25 端口出站：           ", "p25_ok": "开放", "p25_no": "阻断/超时",
        "k_deny": "主流平台被拒概率：      ",
        "risk_low": "极低/低风控", "risk_mid": "中等风控", "risk_high": "高风控",
        "st_ok": "放行", "st_blk": "拦截/拒访",
        "grp_hw": "── [硬件与系统拓扑] ──", "grp_eval": "── [综合量化评估] ──",
        "grp_seq": "── [顺序大块吞吐 · Sequential] ──", "grp_rnd": "── [随机小块 IOPS · Random 4K/8K/16K] ──",
        "grp_ip_base": "── [IP 基础画像] ──", "grp_ip_risk": "── [多源 API 风控测算与构成] ──", "grp_ip_plat": "── [主流平台可达性] ──",
        "reg_ap": "亚太", "reg_us": "美洲", "reg_eu": "欧洲",
        "s9": "九、文件系统元数据 (10,000 × 4KB) 与通电寿命溯源",
        "k_meta": "元数据吞吐：", "meta_val": "创建 {c} f/s | Stat {s} f/s\n读 {r} f/s | 删 {d} f/s",
        "k_smart": "SMART 寄存器：          ", "smart_poh": " (通电 {h} h)",
        "k_ext4": "Ext4 超级块记账：       ", "ext4_val": "创建于 {cr} | 挂载次数 {mc} | 累计写入 {lw}",
        "k_url": "在线结果页：            ",
        "skip_txt": "？？？",
        "ns_cmd": "一键复测命令", "ns_url": "在线报告",
        "done_msg": "测试完成，点击查看你的在线测评报告：",
        "res_link": "测试结果",
        "card_tab": "可视化战报",
        "tabs": ["全部", "基本信息", "硬盘矩阵", "持久时序", "互联与IP", "元数据与寿命"],
    },
    "en": {
        "title": "PT / Storage / Backup VPS Objective Benchmark Report",
        "algo_line": "Adaptive 50% Capacity ({gb} GB) · {mins}-Min Budget",
        "time_ver": "Report Time: {t}  |  Version: {v}",
        "credits_hdr": "Acknowledgments & Upstream Tools:",
        "s1": "1. Operating System & Block Device Topology",
        "k_virt": "Virtualization:         ", "k_os": "OS / Kernel:            ",
        "k_cpu": "CPU Model:              ", "cpu_sub": "{cores} Core(s), {mhz}, Load {load}",
        "k_mem": "Memory / Swap:          ", "mem_val": "RAM {mem} | Swap {swap}",
        "k_disk": "Storage Media:          ", "disk_val": "{model}  Total {tot}G, Used {used}G, Avail {avail}G",
        "k_dev": "Block Device:           ", "dev_val": "{dev} ({fs}) | ROTA={rota} | Sched={sched}",
        "k_cache": "Cache & Alignment:      ", "cache_val": "write_cache={wc} | RA={ra}KB | Sector={sec} | TRIM={trim}",
        "trim_yes": "Supported", "trim_no": "Unsupported",
        "k_spec": "Benchmark File Size:    ", "spec_val": "50% Adaptive Stress File = {sgb} GB (Matrix {mgb} GB, {ioe} direct={dir})",
        "k_layout": "Storage Layout:", "k_env": "Environment:",
        "k_gb": "CPU {ver}:", "k_gb_skip": "CPU Score:", "k_gb_url": "Score Details:",
        "gb_sc": "Single-Core", "gb_mc": "Multi-Core",
        "k_oscore": "Oversell (Low↓):",
        "os_sub": "Ref: Dedicated {media} (0=Dedicated, 100=Severe)\nBW {d_bw} | 4K {d_4k} | TailLat {d_lat} | Drop {d_drop}",
        "os_t0": "Minimal / Near-Dedicated", "os_t1": "Light Sharing", "os_t2": "Moderate Overselling", "os_t3": "Heavy Overselling",
        "k_dscore": "Disk Score (High↑):",
        "ds_sub": "Seq {s_seq} | 4K {s_4k} | Lat {s_lat}\nConc {s_conc} | Sust {s_sust} | Meta {s_meta}",
        "s2": "2. Latency Baseline (ioping)",
        "k_res": "Result:                 ",
        "k_seek": "Direct Random Seek:     ", "k_cread": "Page Cache Read:        ", "k_swrite": "Sync Write (fsync):     ",
        "s3": "3. FIO Synthetic Matrix (libaio, direct=1)",
        "th_item": "Workload", "th_r": "Read BW / IOPS", "th_w": "Write BW / IOPS",
        "s4": "4. Production Workloads & fsync Commit",
        "s5": "5. Small-Block High-Concurrency I/O (PT Seed / Hash / Backup)",
        "lbl_r": "R", "lbl_w": "W",
        "s6": "6. {gb}GB (50% Capacity) Endurance Stress & Per-Minute iostat",
        "k_seq": "Phase A Seq Write:      ", "seq_val": "Written {gb} GB | Avg {bw} MB/s | p99={p99} ms",
        "k_mix": "Phase B Rand Mixed:     ", "mix_val": "R {rbw}MB/s({riops}) | W {wbw}MB/s({wiops}) | p99={p99}ms",
        "th_min": "Min", "th_stg": "Phase", "th_rmb": "R MB/s", "th_wmb": "W MB/s",
        "stg_seq": "50% Seq Write", "stg_mix": "50% Rand Mix", "min_fmt": "M{m:02d}  ",
        "s7": "7. Global Connectivity & Bulk Download Throughput (PT / Backup)",
        "th_node": "Global Hub", "th_rtt": "TCP RTT (min/avg/max)", "th_loss": "Loss",
        "k_dl": "Bulk Download Speed:    ",
        "s8": "8. IP Quality, Platform Access & Denial Probability",
        "k_asn": "ASN / Location:         ", "k_ipattr": "IP Type / Flags:        ",
        "k_ping0": "ping0.cc Geo Check:     ",
        "k_risk": "Composite Risk (↓):",
        "k_risk_src": "Risk Breakdown:",
        "k_dnsbl": "Blacklist (DNSBL):",
        "k_p25": "Port 25 Outbound:       ", "p25_ok": "OPEN", "p25_no": "BLOCKED",
        "k_deny": "Platform Denial:",
        "risk_low": "Low Risk", "risk_mid": "Medium Risk", "risk_high": "High Risk",
        "st_ok": "PASS", "st_blk": "DENIED",
        "grp_hw": "── [Hardware & Topology] ──", "grp_eval": "── [Quantifiable Scores] ──",
        "grp_seq": "── [Sequential Throughput] ──", "grp_rnd": "── [Random 4K/8K/16K IOPS] ──",
        "grp_ip_base": "── [IP Identity & Type] ──", "grp_ip_risk": "── [Multi-API Risk Score & Breakdown] ──", "grp_ip_plat": "── [Platform Reachability] ──",
        "reg_ap": "APAC", "reg_us": "US", "reg_eu": "EU",
        "s9": "9. Filesystem Metadata (10,000 x 4KB) & Lifetime Diagnostics",
        "k_meta": "Metadata Rate:", "meta_val": "Create {c} f/s | Stat {s} f/s\nRead {r} f/s | Unlink {d} f/s",
        "k_smart": "SMART Status:           ", "smart_poh": " (Power-On {h} h)",
        "k_ext4": "Ext4 Superblock:        ", "ext4_val": "Created {cr} | Mounts {mc} | Lifetime Writes {lw}",
        "k_url": "Online Report:          ",
        "skip_txt": "???",
        "ns_cmd": "One-Click Command", "ns_url": "Online Report",
        "done_msg": "Benchmark complete! View your online report:",
        "res_link": "Test Result",
        "card_tab": "Visual Card",
        "tabs": ["All", "Overview", "Disk Matrix", "Endurance", "Net & IP", "Meta & Life"],
    },
}

E = "\x1b"
C_RST, C_B, C_U = f"{E}[0m", f"{E}[1m", f"{E}[4m"
C_CYN, C_GRN, C_YEL, C_RED = f"{E}[36m", f"{E}[32m", f"{E}[33m", f"{E}[31m"
C_BRED = f"{E}[1m{E}[31m"
C_INV = f"{E}[1m{E}[47m{E}[30m"
C_BG_GRN = f"{E}[1m{E}[42m{E}[37m"
C_BG_RED = f"{E}[1m{E}[41m{E}[37m"
C_BG_YEL = f"{E}[1m{E}[43m{E}[30m"


def _is_root():
    return getattr(os, "geteuid", lambda: -1)() == 0


def _disk_space(target_dir):
    st = os.statvfs(target_dir)
    gib = st.f_frsize / 1024**3
    return st.f_blocks * gib, (st.f_blocks - st.f_bfree) * gib, st.f_bavail * gib


def select_writable_target(target_dir=None):
    candidates = (target_dir,) if target_dir is not None else (
        ("/",) if _is_root() else (os.path.expanduser("~"), os.getcwd(), "/tmp")
    )
    for candidate in candidates:
        path = os.path.realpath(candidate)
        if os.path.isdir(path) and os.access(path, os.W_OK | os.X_OK):
            try:
                if target_dir is not None or _is_root() or _disk_space(path)[2] >= 1.0:
                    return path
            except OSError:
                continue
    raise ValueError(f"No writable benchmark directory: {', '.join(candidates)}")


def _space_limits(target_dir, non_root):
    total, used, avail = _disk_space(target_dir)
    used_pct = used * 100.0 / total if total else 0.0
    if avail < 1.5 or (used_pct > 90.0 and avail < 10.0):
        raise ValueError(f"Insufficient disk space ({avail:.2f} GiB available, {used_pct:.1f}% used)")
    cap = avail * (0.35 if used_pct > 65.0 and avail >= 5.0 else 0.80)
    if non_root:
        cap = min(cap, avail * 0.25, 16.0)
    return total, used, avail, used_pct, cap


def calc_adaptive_plan(target_dir="/", total_minutes=10.0, probe_write_mbs=150.0,
                       *, probe_read_mbs=None, profile="vps"):
    non_root = not _is_root()
    total_gb, used_gb, avail_gb, used_pct, safe_cap_gb = _space_limits(target_dir, non_root)
    raw_50_gb = total_gb * 0.50
    stress_file_gb = math.floor(min(raw_50_gb, safe_cap_gb) * 100) / 100
    if not math.isfinite(total_minutes) or total_minutes <= 0:
        raise ValueError("minutes must be positive and finite")
    matrix_item_sec = 4 if total_minutes <= 6 else 5 if total_minutes <= 12 else 7
    cap = 4.0 if profile == "dedicated" and probe_write_mbs >= 300 else 1.0 if profile == "container" else 2.0
    speed_cap_gb = max(0.5, min(cap, round(max(probe_write_mbs, 50.0) * 0.012, 2)))
    matrix_file_gb = max(0.5, min(speed_cap_gb, round(stress_file_gb * 0.15, 2)))
    if non_root:
        matrix_file_gb = min(matrix_file_gb, 1.0, stress_file_gb)
    reserve = sum(FIO_JOB_COUNTS.values()) * (matrix_item_sec + 2.8) + 25
    # Keep useful Time A/B samples at five minutes, where startup costs can exceed the nominal budget.
    available = max(2, min(total_minutes, 5) * 30, total_minutes * 60 - reserve)
    extra_minutes = max(0, total_minutes - 10)
    seq_cap = min(total_minutes, 10) * 18 + extra_minutes * 24
    mix_cap = min(total_minutes, 10) * 12 + extra_minutes * 18
    seq_sec = max(1, round(min(seq_cap, available * 0.6)))
    mix_sec = max(1, round(min(mix_cap, available * 0.4)))
    return {
        "target_dir": target_dir, "disk_total_gb": round(total_gb, 2), "disk_used_gb": round(used_gb, 2),
        "disk_avail_gb": round(avail_gb, 2), "target_ratio_pct": 50.0, "stress_file_gb": stress_file_gb,
        "stress_file_clamped": raw_50_gb > safe_cap_gb, "matrix_file_gb": matrix_file_gb,
        "disk_used_pct": round(used_pct, 1), "high_usage_warning": used_pct > 65.0 and avail_gb >= 5.0,
        "budget_total_min": total_minutes, "matrix_item_sec": matrix_item_sec,
        "sustained_seq_sec": seq_sec, "sustained_mix_sec": mix_sec,
        "stress_effective_gb": _stress_effective_gb(stress_file_gb, total_minutes, seq_sec, probe_write_mbs),
        "probe_write_mbs": probe_write_mbs,
        "probe_read_mbs": probe_write_mbs if probe_read_mbs is None else probe_read_mbs,
    }


def _stress_effective_gb(stress_file_gb, minutes, seq_sec, write_mbs):
    estimate = max(4.0, round(max(write_mbs, 40.0) * seq_sec / 1024.0 * 1.35, 1))
    return round(min(stress_file_gb, estimate, 256.0 if minutes <= 12 else 512.0), 2)


def _fio_ramp(runtime):
    return int(runtime >= 4)


def _meta_estimate(write_mbs):
    return max(3.0, min(35.0, 1800.0 / max(write_mbs, 40.0)))


def _phase_estimates(plan, cpu_cores, selected, gb_mode):
    runtime = plan["matrix_item_sec"]
    job_sec = runtime + _fio_ramp(runtime) + 1.8
    write_mbs = plan["probe_write_mbs"]
    estimates = {
        "topo": 2.5,
        "ioping": 4.0 if selected["ioping"] else 0.0,
        **{phase: count * job_sec if selected[phase] else 0.0 for phase, count in FIO_JOB_COUNTS.items()},
        "sustained_a": plan["sustained_seq_sec"] + 5.0 if selected["sustained"] else 0.0,
        "sustained_b": plan["sustained_mix_sec"] + 5.0 if selected["sustained"] else 0.0,
        "network": 14.0 if selected["network"] else 0.0,
        "ip_quality": 8.0 if selected["ip_quality"] else 0.0,
        "meta": _meta_estimate(write_mbs) if selected["meta"] else 0.0,
        "geekbench": (125.0 if cpu_cores >= 8 else 165.0 if cpu_cores >= 3 else 210.0) if gb_mode != "skip" else 0.0,
        "cleanup": 3.0,
    }
    first_fio = next((phase for phase in FIO_JOB_COUNTS if selected[phase]), None)
    if first_fio:
        estimates[first_fio] += min(15.0, plan["matrix_file_gb"] * 1024 / max(write_mbs, 20.0) * 0.15)
    return estimates


def _remaining_seconds(estimates):
    # Network and IP quality start together and share a single wall-clock window.
    return sum(estimates.values()) - min(estimates["network"], estimates["ip_quality"])


_ACTIVE_PROCS = set()


def _kill_all_active_procs():
    for p in list(_ACTIVE_PROCS):
        try:
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass
        try:
            p.wait(timeout=2)
        except Exception:
            pass
    _ACTIVE_PROCS.clear()


def run_cmd(cmd, timeout=120):
    p = None
    try:
        p = subprocess.Popen(
            cmd, shell=isinstance(cmd, str), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            encoding="utf-8", errors="replace", start_new_session=True,
        )
        _ACTIVE_PROCS.add(p)
        out, err = p.communicate(timeout=timeout)
        return p.returncode, (out or "").strip(), (err or "").strip()
    except subprocess.TimeoutExpired:
        if p is not None:
            try: os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            except Exception:
                try: p.kill()
                except Exception: pass
            try: p.communicate(timeout=2)
            except Exception: pass
        return -1, "", "timeout"
    except Exception as e:
        return -1, "", str(e)
    finally:
        if p is not None:
            _ACTIVE_PROCS.discard(p)


def detect_platform_profile(virt_raw, cpu_model, cpu_cores, mem_mb):
    """Auto-classify server platform: dedicated (Bare-Metal), vds, container (LXC/OpenVZ/Docker), or vps."""
    v = (virt_raw or "unknown").strip().lower()
    if os.path.exists("/.dockerenv"):
        return "container", "docker"
    if os.path.exists("/run/.containerenv"):
        return "container", "podman"
    if os.path.exists("/proc/vz") and not os.path.exists("/proc/bc"):
        return "container", "openvz"
    if v in ("none", "", "unknown"):
        v = _read_text("/run/systemd/container").lower() or v
        hint = " ".join(_read_text(path).lower() for path in (
            "/sys/class/dmi/id/product_name", "/sys/class/dmi/id/sys_vendor",
            "/sys/firmware/devicetree/base/hypervisor/compatible",
        ))
        for token, vm in (("virtual machine", "microsoft"), ("vmware", "vmware"), ("virtualbox", "oracle"),
                          ("kvm", "kvm"), ("qemu", "qemu"), ("xen", "xen"), ("bhyve", "bhyve")):
            if v in ("none", "", "unknown") and token in hint:
                v = vm
                break
    if any(k in v for k in ("lxc", "openvz", "docker", "podman", "systemd-nspawn", "wsl", "vz")):
        return "container", v
    _, hv_flag, _ = run_cmd("grep -q ' hypervisor' /proc/cpuinfo 2>/dev/null && echo 1 || echo 0")
    if v in ("none", "", "unknown") and hv_flag != "1":
        return "dedicated", "bare-metal"
    # Distinguish VDS (dedicated CPU passthrough / high-spec physical model) from standard shared VPS
    cm = (cpu_model or "").lower()
    is_passthrough = bool(cm) and ("qemu" not in cm) and ("virtual" not in cm) and ("common kvm" not in cm)
    if v in ("kvm", "xen", "vmware", "microsoft", "bhyve", "qemu") and is_passthrough and int(cpu_cores or 1) >= 2 and int(mem_mb or 0) >= 3500:
        return "vds", f"{v} (VDS)"
    return "vps", v or "unknown"


def probe_fio_capabilities(work_dir):
    """Auto-probe FIO ioengine & O_DIRECT support for LXC/OpenVZ/ZFS/OverlayFS/Dedicated compatibility."""
    test_f = os.path.join(work_dir, ".probe.bin")
    q_f = shlex.quote(test_f)
    if shutil.which("fio"):
        for ioe, direct in (("libaio", 1), ("psync", 1), ("psync", 0)):
            rc, _, _ = run_cmd(f"fio --name=probe --filename={q_f} --size=1M --ioengine={ioe} --direct={direct} --rw=write --bs=4k --runtime=1 --output-format=json", timeout=15)
            Path(test_f).unlink(missing_ok=True)
            if rc == 0:
                return ioe, direct
    try:
        with _io_file(test_f, os.O_CREAT | os.O_RDWR, direct=True) as fd, mmap.mmap(-1, 4096) as block:
            _write_at(fd, block, 0)
            _read_at(fd, block, 0, direct=True)
        return "py-direct", 1
    except OSError:
        return "py-buffered", 0
    finally:
        Path(test_f).unlink(missing_ok=True)


def calc_overselling_index(topo, matrix_res, prod_res, sustained_res):
    """
    Objective 0-100 Overselling Index (Lower is better; 0 = Dedicated Server reference baseline).
    Anchored to dedicated NVMe, SATA SSD, Hybrid and enterprise HDD baselines.
    """
    rota = str(topo.get("rotational", "0")).strip()
    bdev = (topo.get("base_dev", "") + " " + topo.get("disk_model", "")).lower()
    effective = topo.get("effective_media") or ""
    if effective == "Hybrid":
        media = "Hybrid"
        ref_bw, ref_4k, ref_p99 = 300.0, 12000.0, 12.0
    elif effective == "HDD" or (not effective and rota == "1"):
        media = "HDD"
        ref_bw, ref_4k, ref_p99 = 160.0, 180.0, 35.0
    elif effective == "NVMe" or (not effective and "nvme" in bdev):
        media = "NVMe"
        ref_bw, ref_4k, ref_p99 = 1500.0, 60000.0, 2.0
    else:
        media = "SSD"
        ref_bw, ref_4k, ref_p99 = 450.0, 25000.0, 4.0

    # Extract measured metrics
    burst_seq_bw, rnd4k_iops, p99_vals = None, None, []
    if matrix_res:
        by_name = {r.get("name"): r for r in matrix_res if not r.get("error")}
        for k in ("SEQ1M_W_Q32", "SEQ1M_R_Q32", "SEQ1M_W_Q1"):
            if k in by_name:
                val = max(by_name[k].get("w_bw_mbs", 0), by_name[k].get("r_bw_mbs", 0))
                if val > 0:
                    burst_seq_bw = max(burst_seq_bw or 0.0, val)
        for k in ("RND4K_W_Q64", "RND4K_R_Q64", "RND4K_W_Q16", "RND4K_R_Q16"):
            if k in by_name:
                iv = max(by_name[k].get("w_iops", 0), by_name[k].get("r_iops", 0))
                if iv > 0:
                    rnd4k_iops = max(rnd4k_iops or 0.0, iv)
        for k in ("RND4K_W_Q16", "RND4K_R_Q16", "RND8K_70_30"):
            if k in by_name:
                pv = max(by_name[k].get("w_p99_ms", 0), by_name[k].get("r_p99_ms", 0))
                if pv > 0: p99_vals.append(pv)

    if prod_res:
        for r in prod_res:
            if not r.get("error"):
                pv = max(r.get("w_p99_ms", 0), r.get("r_p99_ms", 0))
                if pv > 0: p99_vals.append(pv)

    sust_bw = None
    if sustained_res and isinstance(sustained_res.get("seq_write"), dict) and not sustained_res["seq_write"].get("error"):
        sust_bw = sustained_res["seq_write"].get("w_bw_mbs", 0) or None

    parts = []
    d_bw = d_4k = d_lat = d_drop = "N/A"

    if burst_seq_bw is not None:
        s_bw = max(0.0, min(100.0, (1.0 - burst_seq_bw / ref_bw) * 100.0))
        parts.append((0.30, s_bw))
        d_bw = f"{s_bw:.0f}"
    if rnd4k_iops is not None:
        s_4k = max(0.0, min(100.0, (1.0 - rnd4k_iops / ref_4k) * 100.0))
        parts.append((0.25, s_4k))
        d_4k = f"{s_4k:.0f}"
    if p99_vals:
        avg_p99 = sum(p99_vals) / len(p99_vals)
        s_lat = max(0.0, min(100.0, ((avg_p99 - ref_p99) / (ref_p99 * 8.0)) * 100.0))
        parts.append((0.20, s_lat))
        d_lat = f"{s_lat:.0f}"
    if sust_bw is not None:
        base_cmp = burst_seq_bw if (burst_seq_bw and burst_seq_bw > 0) else ref_bw
        s_drop = max(0.0, min(100.0, (1.0 - sust_bw / max(1.0, base_cmp)) * 100.0))
        parts.append((0.25, s_drop))
        d_drop = f"{s_drop:.0f}"

    if not parts or (not matrix_res and not sustained_res):
        return None

    w_sum = sum(w for w, _ in parts)
    score = round(sum(w * v for w, v in parts) / w_sum, 1)
    tier = "t0" if score <= 15.0 else ("t1" if score <= 35.0 else ("t2" if score <= 60.0 else "t3"))
    return {
        "score": score, "tier": tier, "media": media,
        "d_bw": d_bw, "d_4k": d_4k, "d_lat": d_lat, "d_drop": d_drop,
    }


def _seek_average_ms(ioping):
    """Extract the average from min/avg/max/mdev, normalizing all ioping units."""
    metrics = str((ioping or {}).get("direct_seek", "")).split("/")
    value = metrics[1] if len(metrics) > 1 else metrics[0]
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(ns|[uµμ]s|ms|s)\s*", value)
    if not match:
        return None
    scale = {"ns": 1e-6, "us": 1e-3, "µs": 1e-3, "μs": 1e-3, "ms": 1, "s": 1000}
    return float(match[1]) * scale[match[2]]


def _effective_media(topo, ioping, matrix, buffered_mode=False):
    observed = topo.get("effective_media")
    if observed in ("Hybrid", "Virtual/FS"):
        return observed
    seq_w = rnd_iops = 0.0
    if not buffered_mode:
        rows = {row["name"]: row for row in matrix or [] if not row.get("error")}
        seq_w = rows.get("SEQ1M_W_Q32", {}).get("w_bw_mbs", 0)
        rnd_iops = rows.get("RND4K_R_Q1", {}).get("r_iops", 0)
    seek_ms = _seek_average_ms(ioping) if ioping and ioping.get("direct_seek_direct", True) else None
    if str(topo.get("rotational")).strip() == "1":
        virt = str(topo.get("virt") or "").lower()
        virtualized = topo.get("virtualized", topo.get("profile") in ("vps", "vds", "container") or
                               any(kind in virt for kind in ("kvm", "qemu", "vm", "xen", "lxc", "vz", "container")))
        if virtualized and (
                (seek_ms is not None and seek_ms < 1.5) or rnd_iops >= 500 or seq_w >= 350):
            return "SSD (Virtual ROTA=1)"
        return "HDD"
    identity = f"{topo.get('disk_model', '')} {topo.get('base_dev', '')} {topo.get('mount_dev', '')}".lower()
    return "NVMe" if observed == "NVMe" or "nvme" in identity or seq_w >= 1200 else "SSD"


def calc_disk_score(topo, ioping_res, matrix_res, prod_res, conc_res, sustained_res, meta_res):
    """
    Objective 0-100 comprehensive Disk Quality Score (Higher is better) across all executed dimensions:
    Sequential throughput (20%), Random 4K IOPS (25%), Latency & fsync (15%),
    High-Concurrency PT/Backup (15%), 50% Sustained Endurance (15%), Metadata (10%).
    """
    parts = []
    subs = {"s_seq": "-", "s_4k": "-", "s_lat": "-", "s_conc": "-", "s_sust": "-", "s_meta": "-"}

    if matrix_res:
        by_n = {r.get("name"): r for r in matrix_res if not r.get("error")}
        seq_bws = [max(by_n[k].get("r_bw_mbs", 0), by_n[k].get("w_bw_mbs", 0)) for k in ("SEQ1M_R_Q32", "SEQ1M_W_Q32", "SEQ1M_W_Q1") if k in by_n]
        if seq_bws:
            avg_seq = sum(seq_bws) / len(seq_bws)
            s_seq = min(100.0, (avg_seq / 2000.0) ** 0.55 * 100.0)
            parts.append((0.20, s_seq)); subs["s_seq"] = f"{s_seq:.0f}"
        iops_4k = [max(by_n[k].get("r_iops", 0), by_n[k].get("w_iops", 0)) for k in ("RND4K_R_Q64", "RND4K_W_Q64", "RND4K_R_Q16", "RND4K_W_Q16") if k in by_n]
        if iops_4k:
            avg_4k = sum(iops_4k) / len(iops_4k)
            s_4k = min(100.0, (avg_4k / 80000.0) ** 0.42 * 100.0)
            parts.append((0.25, s_4k)); subs["s_4k"] = f"{s_4k:.0f}"

    lat_vals = []
    if matrix_res:
        for r in matrix_res:
            if not r.get("error") and r.get("name") in ("RND4K_R_Q16", "RND4K_W_Q16", "RND8K_70_30"):
                pv = max(r.get("r_p99_ms", 0), r.get("w_p99_ms", 0))
                if pv > 0: lat_vals.append(pv)
    if prod_res:
        for r in prod_res:
            if not r.get("error"):
                pv = max(r.get("r_p99_ms", 0), r.get("w_p99_ms", 0))
                if pv > 0: lat_vals.append(pv)
    if lat_vals:
        avg_lat = sum(lat_vals) / len(lat_vals)
        s_lat = max(5.0, min(100.0, 100.0 / (1.0 + (avg_lat / 15.0) ** 0.85)))
        parts.append((0.15, s_lat)); subs["s_lat"] = f"{s_lat:.0f}"
    elif ioping_res:
        ms_v = _seek_average_ms(ioping_res)
        if ms_v is not None:
            s_lat = max(5.0, min(100.0, 100.0 / (1.0 + (ms_v / 3.0) ** 0.75)))
            parts.append((0.15, s_lat)); subs["s_lat"] = f"{s_lat:.0f}"

    if conc_res:
        cbws = [r.get("r_bw_mbs", 0) + r.get("w_bw_mbs", 0) for r in conc_res if not r.get("error")]
        if cbws:
            avg_c = sum(cbws) / len(cbws)
            s_conc = min(100.0, (avg_c / 800.0) ** 0.50 * 100.0)
            parts.append((0.15, s_conc)); subs["s_conc"] = f"{s_conc:.0f}"

    if sustained_res and isinstance(sustained_res.get("seq_write"), dict) and not sustained_res["seq_write"].get("error"):
        sw_bw = sustained_res["seq_write"].get("w_bw_mbs", 0)
        s_sust = min(100.0, (sw_bw / 1000.0) ** 0.52 * 100.0)
        parts.append((0.15, s_sust)); subs["s_sust"] = f"{s_sust:.0f}"

    if meta_res and meta_res.get("create_fps", 0) > 0:
        avg_m = (meta_res.get("create_fps", 0) + meta_res.get("read_fps", 0) + meta_res.get("delete_fps", 0)) / 3.0
        s_meta = min(100.0, (avg_m / 60000.0) ** 0.45 * 100.0)
        parts.append((0.10, s_meta)); subs["s_meta"] = f"{s_meta:.0f}"

    if not parts or (not matrix_res and not sustained_res):
        return None

    score = round(sum(w * v for w, v in parts) / sum(w for w, _ in parts), 1)
    grade = "S+" if score >= 90 else ("S" if score >= 80 else ("A" if score >= 70 else ("B" if score >= 55 else ("C" if score >= 40 else "D"))))
    return {"score": score, "grade": grade, **subs}


def _read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _entries(path):
    try:
        return sorted(os.listdir(path))
    except OSError:
        return []


def _proc_mounts():
    def unescape(field):
        return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), field)

    return [tuple(map(unescape, line.split()[:4])) for line in _read_text("/proc/mounts").splitlines()
            if len(line.split()) >= 4]


def _sys_block_inventory():
    rows = []
    for disk in _entries("/sys/block"):
        base = f"/sys/block/{disk}"
        rota, model = _read_text(f"{base}/queue/rotational"), _read_text(f"{base}/device/model")
        for name, parent, path in [(disk, "", base)] + [
                (child, disk, f"{base}/{child}") for child in _entries(base)
                if os.path.isfile(f"{base}/{child}/partition")]:
            size = _read_text(f"{path}/size")
            rows.append(dict(name=name, kname=name, pkname=parent, type="part" if parent else "disk",
                             size=int(size) * 512 if size.isdigit() else 0, rota=rota, model=model))
    return rows


def discover_storage_inventory(target_dir="/"):
    """Build a namespace-aware storage inventory without opening raw block devices."""
    rc, output, _ = run_cmd(["lsblk", "-J", "-b", "-o",
                             "NAME,KNAME,PKNAME,TYPE,SIZE,ROTA,FSTYPE,MOUNTPOINT,MODEL,TRAN"], timeout=5)
    try:
        tree = json.loads(output).get("blockdevices") if rc == 0 else None
    except (ValueError, AttributeError):
        tree = None

    nodes, parents = {}, {}

    def add(rows, parent=""):
        for row in rows:
            name = row.get("kname") or row["name"]
            links = parents.setdefault(name, set())
            links.update(filter(None, (parent, row.get("pkname"))))
            nodes[name] = {**nodes.get(name, {}), **row}
            add(row.get("children") or [], name)

    add(tree or _sys_block_inventory())
    aliases = {}
    for name, row in nodes.items():
        for alias in (name, row["name"], _read_text(f"/sys/block/{name}/dm/name")):
            if alias:
                aliases[alias] = name
        slaves = _entries(f"/sys/block/{name}/slaves")
        parents[name].update(slaves)

    for name, links in parents.items():
        parents[name] = {aliases.get(link, link) for link in links} - {name}

    def device_key(dev):
        if not dev.startswith("/dev/"):
            return ""
        return aliases.get(os.path.basename(os.path.realpath(dev)), aliases.get(os.path.basename(dev), ""))

    def mount_key(dev, mount):
        key = device_key(dev)
        if not key and dev.startswith("/dev/"):
            try:
                num = os.stat(mount).st_dev
                link = f"/sys/dev/block/{os.major(num)}:{os.minor(num)}"
                if os.path.islink(link):
                    key = aliases.get(os.path.basename(os.path.realpath(link)), "")
            except (OSError, AttributeError):
                pass
        return key

    mounts = list(_proc_mounts())
    swaps = {device_key(line.split()[0]) for line in _read_text("/proc/swaps").splitlines()[1:] if line.split()}
    mounted = {}
    for src, mount, fs, _ in mounts:
        key = mount_key(src, mount)
        if key:
            mounted.setdefault(key, []).append((mount, fs))
    for name, row in nodes.items():
        if row.get("mountpoint") and name not in mounted:
            mounted[name] = [(row["mountpoint"], row.get("fstype") or "")]
            if not any(mount == row["mountpoint"] for _, mount, _, _ in mounts):
                mounts.append((f"/dev/{name}", row["mountpoint"], row.get("fstype") or "", ""))

    for fsid in _entries("/sys/fs/btrfs"):
        members = _entries(f"/sys/fs/btrfs/{fsid}/devices")
        for member in members:
            if member in mounted:
                for device in members:
                    mounted.setdefault(device, mounted[member])
                break

    def ancestors(names):
        seen, pending = set(), list(names)
        while pending:
            name = pending.pop()
            if name not in seen:
                seen.add(name)
                pending.extend(parents.get(name, ()))
        return seen

    busy = ancestors(set(mounted) | (swaps - {""}))
    if any(name.startswith("dm-") for name in nodes) and _is_root() and shutil.which("dmsetup"):
        _, cache_status, _ = run_cmd(["dmsetup", "status", "--target", "cache"], timeout=3)
        dm_cache = {aliases.get(line.split(":", 1)[0].strip()) for line in cache_status.splitlines()}
    else:
        dm_cache = set()

    media_by_name = {}
    for name, row in nodes.items():
        rota = row.get("rota")
        rota = "1" if rota is True else "0" if rota is False else str(rota or "0") if rota is not None else ""
        stack_rota = set()
        if name.startswith(("dm-", "md")):
            for slave in ancestors(parents[name]):
                value = _read_text(f"/sys/block/{slave}/queue/rotational")
                if not value:
                    value = nodes.get(slave, {}).get("rota")
                if value in ("0", "1", 0, 1):
                    stack_rota.add(int(value))
        label = f"{name} {row['name']}".lower()
        if name.startswith("nvme") or row.get("tran") == "nvme":
            media = "NVMe"
        elif (name.startswith("bcache") or name in dm_cache or re.search(r"dm-cache|lvmcache", label)
              or stack_rota == {0, 1}):
            media = "Hybrid"
        else:
            media = {"1": "HDD", "0": "SSD"}.get(rota, "Virtual/FS")
        media_by_name[name] = media

    gib = 1024**3
    disks, unmounted, by_name = [], [], {}
    for name, row in nodes.items():
        if re.match(r"^(loop|ram|zram|sr|fd|nbd)\d", name) and name not in mounted:
            continue
        mount, fs = mounted.get(name, [("", row.get("fstype") or "")])[0]
        size = int(row.get("size") or 0) / gib
        backing = ancestors((name,))
        media = media_by_name[name]
        if any(media_by_name.get(parent) == "Hybrid" for parent in backing):
            media = "Hybrid"
        model = next((str(nodes[parent]["model"]).strip() for parent in [name, *sorted(backing - {name})]
                      if parent in nodes and nodes[parent].get("model")), "")
        dev = f"/dev/{name}"
        display_name = row["name"]
        if name.startswith("dm-") and os.path.exists(f"/dev/mapper/{display_name}"):
            dev = f"/dev/mapper/{display_name}"
        if not mount and name in busy:
            child_m = [
                entry for child, mlist in mounted.items()
                if child != name and name in ancestors((child,))
                for entry in mlist
            ]
            if child_m:
                mount, child_fs = child_m[0]
                fs = fs or child_fs
        disk = dict(name=name, dev=dev, size_gb=round(size, 2), media=media,
                    fstype=fs or ("unformatted" if tree else "unknown"), mountpoint=mount,
                    model=model, mounted=bool(mount))
        by_name[name] = disk
        if row.get("type") != "part":
            disks.append(disk)
        if not mount and fs.lower() != "swap" and name not in swaps and size >= 1 and name not in busy:
            unmounted.append(disk)

    def describe(src, mount, fs):
        disk = by_name.get(mount_key(src, mount))
        if disk:
            return {**disk, "mountpoint": mount, "fstype": fs or disk["fstype"], "mounted": True}
        try:
            size, _, _ = _disk_space(mount)
        except (OSError, AttributeError):
            size = 0.0
        if fs.startswith(("nfs", "fuse", "cifs", "smb")):
            src = fs
        return dict(name=src, dev=src, size_gb=round(size, 2), media="Virtual/FS", fstype=fs,
                    mountpoint=mount, model="", mounted=True)

    target_path = os.path.realpath(target_dir)
    target_mount = next(((src, mount, fs) for src, mount, fs, _ in reversed(
        sorted(mounts, key=lambda entry: len(entry[1])))
        if target_path == mount or target_path.startswith(mount.rstrip("/") + "/")), ("unknown", "/", ""))
    target = describe(*target_mount)
    # A shielded, mounted /dev source may still expose a real usable volume.
    if target["media"] == "Virtual/FS" and not any(disk["dev"] == target["dev"] for disk in disks):
        disks.append(target)
    data = {}
    for src, mount, fs, opts in mounts:
        if (mount == "/" or re.match(r"^/(?:boot|snap|run|dev|proc|sys)(?:/|$)", mount)
                or fs in {"tmpfs", "devtmpfs", "squashfs", "overlay", "ramfs", "autofs", "nsfs"}
                or "ro" in opts.split(",") or not os.path.isdir(mount)
                or not os.access(mount, os.W_OK | os.X_OK)):
            continue
        try:
            if _disk_space(mount)[2] >= 1:
                data[mount] = describe(src, mount, fs)
        except OSError:
            pass

    cache = any(disk["media"] == "Hybrid" for disk in by_name.values())
    media = {disk["media"] for disk in disks}
    mixed = "HDD" in media and bool(media & {"SSD", "NVMe"})
    multi = len(disks) > 1 or bool(unmounted or data)
    layout = ("hybrid_cache" if cache else "hybrid_multi" if mixed else "shared_fs"
              if target["media"] == "Virtual/FS" else "multi_disk" if multi else "single")
    return dict(disks=disks, mounted_data_disks=list(data.values()), unmounted_disks=unmounted,
                target_disk=target, hybrid_detected=cache or mixed, multi_disk_detected=multi,
                storage_layout=layout, effective_media=target["media"])


def _block_devices(mount_dev):
    if not mount_dev.startswith("/dev/"):
        return "", ""
    quoted = shlex.quote(mount_dev)
    _, parent, _ = run_cmd(f"lsblk -no PKNAME {quoted} 2>/dev/null | head -n1")
    _, resolved, _ = run_cmd(f"readlink -f {quoted} 2>/dev/null")
    logical = os.path.basename(resolved or mount_dev)
    candidate = logical if os.path.isdir(f"/sys/block/{logical}") or not parent else parent
    preferred = candidate or logical
    seen = set()
    while candidate and candidate not in seen:
        seen.add(candidate)
        sys_dir = f"/sys/class/block/{candidate}"
        try:
            slaves = sorted(os.listdir(f"{sys_dir}/slaves"))
        except OSError:
            slaves = []
        if slaves:
            candidate = slaves[0]
        elif os.path.isfile(f"{sys_dir}/partition"):
            candidate = os.path.basename(os.path.dirname(os.path.realpath(sys_dir)))
        else:
            break
    base = candidate if candidate and os.path.isdir(f"/sys/block/{candidate}") else ""
    iostat_dev = preferred if preferred and (base or os.path.exists(f"/sys/class/block/{preferred}")) else ""
    return base, iostat_dev


def _system_memory():
    fields = {}
    for line in _read_text("/proc/meminfo").splitlines():
        key, _, value = line.partition(":")
        match = re.match(r"\s*(\d+)", value)
        if match:
            fields[key] = int(match[1])
    total = fields.get("MemTotal", 0)
    free = fields.get("MemFree", 0)
    available = min(total, fields.get("MemAvailable", free + fields.get("Buffers", 0) + fields.get("Cached", 0)))
    swap = fields.get("SwapTotal", 0)
    swap_used = max(0, swap - fields.get("SwapFree", 0))
    return (total // 1024, f"{total // 1024}M (Used {(total - available) // 1024}M / Avail {available // 1024}M)",
            f"{swap // 1024}M (Used {swap_used // 1024}M)" if swap else "0M")


def _system_cpu():
    fields = {}
    for line in _read_text("/proc/cpuinfo").splitlines():
        key, _, value = line.partition(":")
        if value.strip():
            fields.setdefault(key.strip(), value.strip())
    model = next((fields[key] for key in ("model name", "Hardware", "Processor", "uarch", "Model")
                  if fields.get(key) and not fields[key].isdigit()), "")
    if not model and shutil.which("lscpu"):
        _, info, _ = run_cmd(["lscpu"], timeout=3)
        match = re.search(r"^Model name:\s*(.+)", info, re.M)
        model = match[1] if match else ""
    try:
        cores = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        cores = os.cpu_count() or 1
    mhz = _num(fields.get("cpu MHz"))
    if mhz is None:
        khz = _num(_read_text("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"))
        mhz = khz / 1000 if khz is not None else None
    return model, str(cores), f"{mhz:.3f}MHz" if mhz is not None else "N/A"


def collect_system_topology(target_dir="/", forced_profile="auto", public_ip=None, network_env=None):
    _, virt_raw, _ = run_cmd('v=$(systemd-detect-virt 2>/dev/null || true); echo "${v:-unknown}"')
    virt_raw = (virt_raw or "unknown").splitlines()[0].strip()
    _, os_rel, _ = run_cmd("grep '^PRETTY_NAME=' /etc/os-release 2>/dev/null | cut -d= -f2- | tr -d '\"'")
    _, kernel, _ = run_cmd("uname -r")
    _, arch, _ = run_cmd("uname -m")
    _, loadavg, _ = run_cmd("awk '{print $1\", \"$2\", \"$3}' /proc/loadavg")
    cpu_model, cpu_cores, cpu_mhz = _system_cpu()
    mem_total_mb, mem_line, swap_line = _system_memory()
    raw_ip = _detect_public_ip() if public_ip is None else public_ip
    if "." in raw_ip and ":" not in raw_ip:
        masked_ip = ".".join(raw_ip.split(".")[:2]) + ".*.*"
    elif ":" in raw_ip:
        masked_ip = ":".join(ipaddress.ip_address(raw_ip).exploded.split(":")[:2]) + ":*:*"
    else:
        masked_ip = "Unknown"

    profile, virt_disp = detect_platform_profile(virt_raw, cpu_model, cpu_cores, mem_total_mb)
    virtualized = profile != "dedicated"
    if forced_profile in ("dedicated", "vds", "vps", "container"):
        profile = forced_profile

    inventory = discover_storage_inventory(target_dir)
    target_disk = inventory.pop("target_disk")
    inventory["disks"] = inventory["disks"][:12]
    inventory["unmounted_disks"] = inventory["unmounted_disks"][:8]
    inventory["mounted_data_disks"] = inventory["mounted_data_disks"][:12]
    dev_src, fs_type = target_disk["dev"], target_disk["fstype"]
    base_dev, iostat_dev = _block_devices(dev_src)
    sb = shlex.quote(f"/sys/block/{base_dev}") if base_dev else ""
    if sb:
        _, model, _ = run_cmd(f"cat {sb}/device/model 2>/dev/null || echo 'Physical/Virtual Disk'")
        _, rota, _ = run_cmd(f"cat {sb}/queue/rotational 2>/dev/null || echo '?'")
        _, sched, _ = run_cmd(f"cat {sb}/queue/scheduler 2>/dev/null || echo '?'")
        _, ra_kb, _ = run_cmd(f"cat {sb}/queue/read_ahead_kb 2>/dev/null || echo '?'")
        _, wcache, _ = run_cmd(f"cat {sb}/queue/write_cache 2>/dev/null || echo '?'")
        _, log_s, _ = run_cmd(f"cat {sb}/queue/logical_block_size 2>/dev/null || echo '512'")
        _, phy_s, _ = run_cmd(f"cat {sb}/queue/physical_block_size 2>/dev/null || echo '512'")
        _, disc, _ = run_cmd(f"cat {sb}/queue/discard_granularity 2>/dev/null || echo '0'")
    else:
        model, rota, sched, ra_kb, wcache, log_s, phy_s, disc = (
            f"Container/Virtual ({fs_type or 'fs'})", "?", "host-managed", "?", "?", "512", "512", "0"
        )
    if rota == "?":
        rota = {"HDD": "1", "SSD": "0", "NVMe": "0"}.get(target_disk["media"], "?")

    return {
        **inventory, **(network_env if network_env is not None else detect_network_environment(raw_ip, None)),
        "non_root": not _is_root(), "target_dir": target_dir, "virtualized": virtualized,
        "masked_ip": masked_ip, "virt": virt_disp, "profile": profile, "arch": arch,
        "os": f"{os_rel} {kernel}".strip(), "loadavg": loadavg,
        "cpu_model": cpu_model or f"{arch} CPU", "cpu_cores": cpu_cores or "1", "cpu_mhz": cpu_mhz or "N/A",
        "mem": mem_line, "swap": swap_line, "mount_dev": dev_src or "unknown",
        "base_dev": f"/dev/{base_dev}" if base_dev else "virtual",
        "has_block_dev": bool(sb or iostat_dev), "iostat_dev": iostat_dev,
        "fs_type": fs_type or "unknown", "disk_model": model.strip(), "rotational": rota, "scheduler": sched,
        "read_ahead_kb": ra_kb, "write_cache": wcache, "sector": f"{log_s}B / {phy_s}B",
        "trim_supported": int(disc or 0) > 0,
    }


def collect_poweron_lifetime(mount_dev, base_dev, fs_type="ext4"):
    if not _is_root():
        reason = "Requires root (Non-root/Box)"
        return dict(smart_available=False, smart_power_on_hours=None, smart_raw_status=reason,
                    fs_created=reason, mount_count=reason, lifetime_writes=reason)
    smart_avail, poh, smart_status = False, None, "Unavailable (Virtual/Container/Shielded)"
    if shutil.which("smartctl") and base_dev.startswith("/dev/") and os.path.exists(base_dev):
        _, smart_out, _ = run_cmd(f"smartctl -a {shlex.quote(base_dev)} 2>&1 | head -n 60")
        if smart_out and "Unavailable" not in smart_out and "failed" not in smart_out.lower() and "Permission denied" not in smart_out:
            smart_avail = True
            smart_status = "Available"
            m = re.search(r'(?:Power_On_Hours|Power On Hours).*?([\d,]+)\s*$', smart_out, re.M)
            if m: poh = m.group(1).replace(",", "")
    cr_s = mc_s = lw_s = f"N/A ({fs_type})"
    if shutil.which("tune2fs") and (fs_type or "").startswith("ext") and mount_dev.startswith("/dev/"):
        _, t2fs, _ = run_cmd(f"tune2fs -l {shlex.quote(mount_dev)} 2>/dev/null")
        cr = re.search(r'Filesystem created:\s*(.+)', t2fs)
        mc = re.search(r'Mount count:\s*(\d+)', t2fs)
        lw = re.search(r'Lifetime writes:\s*(.+)', t2fs)
        cr_s = cr.group(1).strip() if cr else "N/A"
        mc_s = mc.group(1).strip() if mc else "N/A"
        lw_s = lw.group(1).strip() if lw else "N/A"
    return {
        "smart_available": smart_avail, "smart_power_on_hours": poh,
        "smart_raw_status": smart_status,
        "fs_created": cr_s, "mount_count": mc_s, "lifetime_writes": lw_s,
    }


def _geekbench_scores(output):
    return tuple(
        re.search(rf"^\s*\|?\s*{core}-Core(?:\s+Score\b|\s*\|)\s*[:|]?\s*(\d[\d,]*)",
                  output, re.I | re.M)
        for core in ("Single", "Multi")
    )


def _geekbench_page_scores(page):
    scores = re.findall(r"class=['\"][^'\"]*\bscore\b[^'\"]*['\"][^>]*>\s*(\d+)\s*<", page, re.I)
    if len(scores) >= 2:
        return tuple(scores[:2])
    matches = [
        re.search(rf"{core}-Core Score\s*(?:<[^>]+>\s*)*[:|]?\s*(\d[\d,]*)", page, re.I)
        for core in ("Single", "Multi")
    ]
    return tuple(match.group(1).replace(",", "") if match else None for match in matches)


def run_geekbench(mode, work_dir):
    """Run full Geekbench 5 or Geekbench 6 CPU benchmark (Single-Core & Multi-Core) inside work_dir."""
    mode = (mode or "skip").lower()
    if mode not in ("gb5", "gb6"):
        return None
    ver_label = "Geekbench 5" if mode == "gb5" else "Geekbench 6"
    _, arch, _ = run_cmd("uname -m")
    if arch not in ("x86_64", "amd64", "aarch64", "arm64"):
        return {"version": ver_label, "single_core": f"Unsupported({arch})", "multi_core": f"Unsupported({arch})", "url": ""}
    versions = ("5.5.1",) if mode == "gb5" else ("6.7.2", "6.7.1", "6.3.0")
    platform = "LinuxARMPreview" if arch in ("aarch64", "arm64") else "Linux"
    bin_name = "geekbench5" if mode == "gb5" else "geekbench6"
    gb_dir = os.path.join(work_dir, f"_{mode}")
    os.makedirs(gb_dir, exist_ok=True)
    tgz = os.path.join(gb_dir, "gb.tar.gz")
    result = {"version": ver_label, "single_core": "N/A", "multi_core": "N/A", "url": ""}
    try:
        for version in versions:
            url = f"https://cdn.geekbench.com/Geekbench-{version}-{platform}.tar.gz"
            if shutil.which("curl"):
                rc, code, _ = run_cmd(["curl", "-q", "--proto", "=https", "-fsSLm", "120", "-w", "%{http_code}", "-o", tgz, url], timeout=122)
                if rc == 0 and code == "200":
                    break
            else:
                try:
                    with _urllib_open(url, 20) as response, open(tgz, "wb") as file:
                        shutil.copyfileobj(response, file, 256 * 1024)
                    break
                except (OSError, http.client.HTTPException):
                    continue
        else:
            return {**result, "error": "download_failed"}
        try:
            if hasattr(tarfile, "data_filter"):
                with tarfile.open(tgz, "r:gz") as archive:
                    archive.extractall(gb_dir, filter="data")
            else:
                # Older Python lacks the safe tar extraction filter.
                with tarfile.open(tgz, "r:gz") as archive:
                    for member in archive:
                        if (not member.isfile() or Path(member.name).name != bin_name
                                or member.size > 512 * 1024**2):
                            continue
                        with archive.extractfile(member) as source, open(os.path.join(gb_dir, bin_name), "xb") as dest:
                            shutil.copyfileobj(source, dest)
                        break
        except (OSError, tarfile.TarError, EOFError):
            return {**result, "error": "archive_invalid"}
        bin_path = next((os.path.join(root, bin_name) for root, _, files in os.walk(gb_dir) if bin_name in files), None)
        if not bin_path:
            return {**result, "error": "binary_missing"}
        os.chmod(bin_path, os.stat(bin_path).st_mode | 0o100)
        _, out, err = run_cmd([bin_path, "--upload"], timeout=600)
        combined = out + "\n" + err
        match = re.search(r"https://browser\.geekbench\.com/v[56]/cpu/\d+", combined)
        res_url = match.group(0) if match else ""
        scores = [m.group(1).replace(",", "") if m else None for m in _geekbench_scores(combined)]
        if not all(scores) and res_url:
            code, page, _ = _curl_fetch(res_url, timeout=15, family_flag=None, headers=CHROME_HEADERS)
            if code == 200:
                scores = [a or b for a, b in zip(scores, _geekbench_page_scores(page))]
            if not all(scores):
                try:
                    req = urllib.request.Request(res_url, headers=CHROME_HEADERS)
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        page = resp.read().decode("utf-8", errors="replace")
                    scores = [a or b for a, b in zip(scores, _geekbench_page_scores(page))]
                except (OSError, ValueError):
                    pass
        result.update(single_core=scores[0] or "N/A", multi_core=scores[1] or "N/A", url=res_url)
        if not all(scores) and res_url:
            result["note"] = "Scores require browser view (CF challenge)"
        return result
    finally:
        shutil.rmtree(gb_dir, ignore_errors=True)


_DIRECT_ERRORS = {errno.EINVAL, errno.EOPNOTSUPP, errno.ENOSYS}


@contextmanager
def _io_file(path, flags, direct=False):
    if direct:
        if not (hasattr(os, "O_DIRECT") and hasattr(os, "preadv") and hasattr(os, "pwrite")):
            raise OSError(errno.ENOSYS, "Aligned direct I/O unavailable")
        flags |= os.O_DIRECT
    fd = os.open(path, flags, 0o600)
    try:
        yield fd
    finally:
        os.close(fd)


def _write_at(fd, block, offset):
    if os.pwrite(fd, block, offset) != len(block):
        raise OSError(errno.EIO, "Short benchmark write")


def _read_at(fd, block, offset, direct):
    size = os.preadv(fd, [block], offset) if direct else len(os.pread(fd, len(block), offset))
    if size != len(block):
        raise OSError(errno.EIO, "Short benchmark read")


def _python_ioping(work_dir, res):
    path = os.path.join(work_dir, ".latency.bin")
    block_size = 4096
    try:
        with open(path, "wb") as file:
            file.write(os.urandom(8 * 1024**2))
            file.flush()
            os.fsync(file.fileno())
        offsets = random.sample(range(2048), 20)
        for key in ("direct_seek", "cached_read", "sync_write"):
            if res.get(key) not in (None, "N/A"):
                continue
            write = key == "sync_write"
            direct_requested = key != "cached_read"
            flags = os.O_RDWR | getattr(os, "O_SYNC", 0) if write else os.O_RDONLY
            for direct in (True, False) if direct_requested else (False,):
                samples = []
                try:
                    with _io_file(path, flags, direct) as fd, mmap.mmap(-1, block_size) as block:
                        if key == "cached_read":
                            os.pread(fd, block_size, 0)
                        for offset in offsets:
                            offset = offset * block_size if direct_requested else 0
                            if write:
                                block[:] = os.urandom(block_size)
                            elif key == "direct_seek" and not direct and hasattr(os, "posix_fadvise"):
                                try:
                                    os.posix_fadvise(fd, offset, block_size, os.POSIX_FADV_DONTNEED)
                                except OSError:
                                    pass
                            started = time.perf_counter_ns()
                            if write:
                                _write_at(fd, block, offset)
                                if not getattr(os, "O_SYNC", 0):
                                    os.fsync(fd)
                            else:
                                _read_at(fd, block, offset, direct)
                            samples.append((time.perf_counter_ns() - started) / 1e6)
                except OSError:
                    continue
                avg = sum(samples) / len(samples)
                mdev = math.sqrt(sum((value - avg)**2 for value in samples) / len(samples))
                res[key] = " / ".join(f"{value * 1000:.2f} us" if value < 1 else f"{value:.3f} ms"
                                      for value in (min(samples), avg, max(samples), mdev))
                if key == "direct_seek":
                    res["direct_seek_direct"] = direct
                break
    except OSError:
        pass
    finally:
        Path(path).unlink(missing_ok=True)
    return res


def run_ioping_tests(work_dir):
    if not shutil.which("ioping"):
        return _python_ioping(work_dir, dict.fromkeys(("direct_seek", "cached_read", "sync_write"), "N/A"))
    res = {}
    q_dir = shlex.quote(work_dir)
    for key, flags_list in [
        ("direct_seek", ["-D -c 20 -i 0.05", "-c 20 -i 0.05"]),
        ("cached_read", ["-C -c 20 -i 0.05"]),
        ("sync_write",  ["-D -Y -W -c 20 -i 0.05", "-Y -W -c 20 -i 0.05",
                         "-D -y -W -c 20 -i 0.05", "-y -W -c 20 -i 0.05"]),
    ]:
        val = "N/A"
        for flags in flags_list:
            _, out, _ = run_cmd(f"ioping {flags} {q_dir} 2>&1", timeout=60)
            m = re.search(r'min/avg/max/mdev\s*=\s*([^\n]+)', out)
            if m:
                val = m.group(1).strip()
                if key == "direct_seek":
                    res["direct_seek_direct"] = "-D" in flags.split()
                break
        res[key] = val
    return _python_ioping(work_dir, res) if "N/A" in res.values() else res


def _run_python_io_job(name, filepath, size_gb, rw, bs, iodepth, numjobs, runtime, direct=1,
                       rwmixread=None, fsync=None, ramp_time=0, on_buffered_fallback=None):
    block_size = int(bs[:-1]) * {"K": 1024, "M": 1024**2}[bs[-1].upper()]
    blocks = max(1, int(size_gb * 1024**3) // block_size)
    workers = min(32, blocks, iodepth * numjobs)
    random_access = rw.startswith("rand")
    direction = rw[4:] if random_access else rw
    mix_read = 50 if rwmixread is None else rwmixread
    seq_write = direction == "write" and not random_access

    def run(use_direct):
        with _io_file(filepath, os.O_RDWR | os.O_CREAT, use_direct) as fd:
            write_positions = itertools.count()
            write_lock = threading.Lock()
            started = time.perf_counter_ns()
            sample_start = started + int(ramp_time * 1e9)
            deadline = sample_start + int(runtime * 1e9)

            def worker(index):
                rng = random.Random()
                reads, writes = Counter(), Counter()
                written = 0
                position = index
                with mmap.mmap(-1, block_size) as block:
                    if direction != "read":
                        block[:] = os.urandom(block_size)
                    while time.perf_counter_ns() < deadline:
                        if seq_write:
                            # Issue every offset before advancing the file's populated prefix.
                            with write_lock:
                                slot = next(write_positions) % blocks
                        else:
                            slot = rng.randrange(blocks) if random_access else position
                        offset = slot * block_size
                        position += workers
                        if position >= blocks:
                            position = index
                        read = direction == "read" or (direction == "rw" and rng.randrange(100) < mix_read)
                        if not read:
                            block[:8] = rng.getrandbits(64).to_bytes(8, "little")
                        began = time.perf_counter_ns()
                        if read:
                            _read_at(fd, block, offset, use_direct)
                        else:
                            _write_at(fd, block, offset)
                            written += 1
                            if fsync and written % fsync == 0:
                                os.fsync(fd)
                        if began >= sample_start:
                            # Quantization matches the report's 0.01 ms precision.
                            ticks = round((time.perf_counter_ns() - began) / 10_000)
                            (reads if read else writes)[ticks] += 1
                return reads, writes

            with ThreadPoolExecutor(max_workers=workers) as pool:
                samples = list(pool.map(worker, range(workers)))
            if direction != "read" and (not use_direct or fsync):
                os.fsync(fd)
            elapsed = max((time.perf_counter_ns() - sample_start) / 1e9, 0.001)
        result = {"name": name}
        for prefix, series in zip(("r", "w"), zip(*samples)):
            latencies = Counter()
            for values in series:
                latencies.update(values)
            count = sum(latencies.values())
            result[f"{prefix}_bw_mbs"] = round(count * block_size / (elapsed * 1024**2), 2)
            result[f"{prefix}_iops"] = round(count / elapsed, 1)
            p95, p99 = math.ceil(count * 0.95), math.ceil(count * 0.99)
            result[f"{prefix}_p95_ms"] = result[f"{prefix}_p99_ms"] = 0.0
            cumulative = 0
            for ticks, frequency in sorted(latencies.items()):
                if cumulative < p95 <= cumulative + frequency:
                    result[f"{prefix}_p95_ms"] = ticks / 100
                cumulative += frequency
                if cumulative >= p99:
                    result[f"{prefix}_p99_ms"] = ticks / 100
                    break
            if prefix == "w":
                result["w_bytes"] = count * block_size
        return result

    try:
        # Reads and mixed workloads need allocated, incompressible data instead of sparse holes.
        if direction != "write" or random_access:
            existing = _file_size(filepath)
            if existing < blocks * block_size:
                with open(filepath, "ab") as file:
                    remaining = blocks * block_size - existing
                    while remaining:
                        chunk = min(remaining, 1024**2)
                        file.write(os.urandom(chunk))
                        remaining -= chunk
                    file.flush()
                    os.fsync(file.fileno())
        if direct:
            try:
                return run(True)
            except OSError as error:
                if error.errno not in _DIRECT_ERRORS:
                    raise
        result = run(False)
        if direct and on_buffered_fallback is not None:
            on_buffered_fallback()
        return result
    except OSError as error:
        return {"name": name, "error": True, "reason": errno.errorcode.get(error.errno, "io_error")}


def run_fio_job(name, filepath, size_gb, rw, bs, iodepth, numjobs, runtime, direct=1,
                rwmixread=None, fsync=None, ioengine="libaio", fallocate=None, ramp_time=0,
                probe_write_mbs=150.0, on_buffered_fallback=None):
    if ioengine.startswith("py-") or not shutil.which("fio"):
        return _run_python_io_job(name, filepath, size_gb, rw, bs, iodepth, numjobs, runtime,
                                  direct, rwmixread, fsync, ramp_time, on_buffered_fallback)
    cmd = (
        f"fio --name={shlex.quote(name)} --filename={shlex.quote(filepath)} --size={int(size_gb * 1024)}M "
        f"--ioengine={shlex.quote(ioengine)} --direct={direct} --rw={rw} --bs={bs} "
        f"--iodepth={iodepth} --numjobs={numjobs} --runtime={runtime} --time_based "
        f"--group_reporting --output-format=json"
    )
    if rwmixread is not None: cmd += f" --rwmixread={rwmixread}"
    if fsync is not None: cmd += f" --fsync={fsync}"
    if fallocate is not None: cmd += f" --fallocate={shlex.quote(fallocate)}"
    if ramp_time: cmd += f" --ramp_time={ramp_time}"
    setup_timeout = max(90, int(size_gb * 1024 / max(probe_write_mbs, 25.0) * 0.25))
    timeout = min(runtime + 240, runtime + ramp_time + setup_timeout)
    rc, out, _ = run_cmd(shlex.split(cmd), timeout=timeout)
    if rc != 0 or not out: return {"name": name, "error": True}
    try:
        s_idx, e_idx = out.find("{"), out.rfind("}")
        if s_idx < 0 or e_idx <= s_idx:
            return {"name": name, "error": True}
        j = json.loads(out[s_idx:e_idx + 1])["jobs"][0]
        if j.get("error"):
            return {"name": name, "error": True}
        r, w = j["read"], j["write"]
        result = {"name": name, "w_bytes": w.get("io_bytes", w.get("io_kbytes", 0) * 1024)}
        for prefix, stats in (("r", r), ("w", w)):
            # Older fio versions only expose KiB/s. Missing latency is not zero.
            rate = stats["bw_bytes"] / 1024**2 if "bw_bytes" in stats else stats["bw"] / 1024
            result[prefix + "_bw_mbs"] = round(rate, 2)
            result[prefix + "_iops"] = round(stats["iops"], 1)
            for percentile in (95, 99):
                for key, scale in (("clat_ns", 1e6), ("clat_us", 1e3), ("clat_ms", 1), ("clat", 1e3)):
                    values = stats.get(key, {}).get("percentile", {})
                    value = values.get(f"{percentile}.000000", values.get(str(percentile)))
                    if value is not None:
                        result[f"{prefix}_p{percentile}_ms"] = round(value / scale, 2)
                        break
        return result
    except Exception:
        return {"name": name, "error": True}


def _tcp_hub_rtt(target, family=socket.AF_UNSPEC):
    label, host, port = target
    rtts = []
    try:
        addresses = socket.getaddrinfo(host, port, family, type=socket.SOCK_STREAM)
    except OSError:
        addresses = []

    def connect(address):
        af, socktype, proto, _, sockaddr = address
        with socket.socket(af, socktype, proto) as sock:
            sock.settimeout(2.5)
            started = time.perf_counter()
            sock.connect(sockaddr)
            return (time.perf_counter() - started) * 1000

    if addresses:
        chosen = addresses[0]
        # Try one address from each stack before measuring a fixed endpoint.
        candidates = {chosen[0]: chosen}
        for address in addresses[1:]:
            candidates.setdefault(address[0], address)
        for address in candidates.values():
            try:
                connect(address)
                chosen = address
                break
            except OSError:
                continue
        for _ in range(4):
            try:
                rtts.append(connect(chosen))
            except OSError:
                pass
    return {
        "hub": label, "loss": round((4 - len(rtts)) * 25.0, 0),
        "min": round(min(rtts), 1) if rtts else -1,
        "avg": round(sum(rtts) / len(rtts), 1) if rtts else -1,
        "max": round(max(rtts), 1) if rtts else -1,
    }


def run_global_network_tests(network_env=None):
    """Measure eight TCP hubs concurrently and keep bulk downloads sequential."""
    env = network_env or {}
    flag = "-6" if env.get("has_ipv6") and not env.get("has_ipv4") else None
    family = socket.AF_INET6 if flag else socket.AF_UNSPEC

    def download(name, url):
        mbs = 0.0
        if shutil.which("curl"):
            cmd = ["curl", "-q", "--proto", "=https", "-fsSLm", "15", "-o", os.devnull, "-w", "%{speed_download}"]
            if flag:
                cmd.extend((flag, "--noproxy", "*"))
            rc, speed, _ = run_cmd([*cmd, url], timeout=17)
            if rc == 0 or rc == 28:  # curl still reports throughput for a timed-out partial transfer.
                mbs = round((_num(speed) or 0) / 1024**2, 2)
        else:
            started = time.perf_counter()
            size = 0
            try:
                with _urllib_open(url, 15, flag) as response:
                    while time.perf_counter() - started < 15:
                        chunk = response.read1(128 * 1024)
                        if not chunk:
                            break
                        size += len(chunk)
            except (OSError, http.client.HTTPException):
                pass
            if size:
                mbs = round(size / (max(0.001, time.perf_counter() - started) * 1024**2), 2)
        return {"name": name, "mbs": mbs, "mbps": round(mbs * 8, 1)}

    with ThreadPoolExecutor(max_workers=6) as pool:
        hubs = pool.map(lambda target: _tcp_hub_rtt(target, family), GLOBAL_TCP_TARGETS)
        downloads = [
            download("Cloudflare 50MB", "https://speed.cloudflare.com/__down?bytes=52428800"),
            download("CacheFly 100MB", "https://cachefly.cachefly.net/100mb.test"),
        ]
        if downloads[-1]["mbs"] == 0.0:
            downloads[-1] = download("Cloudflare 100MB", "https://speed.cloudflare.com/__down?bytes=104857600")
        return {"hubs": list(hubs), "downloads": downloads}


def _canonical_ip(value):
    try:
        return str(ipaddress.ip_address(str(value).strip()))
    except ValueError:
        return ""


def _detect_public_ip(family_flag=None):
    endpoints = {
        "-4": ("https://api.ipify.org", "https://ipv4.icanhazip.com"),
        "-6": ("https://api64.ipify.org", "https://ipv6.icanhazip.com"),
    }
    for family in (family_flag,) if family_flag else endpoints:
        urls = endpoints[family]
        for url in urls:
            code, body, _ = _curl_fetch(url, timeout=4, family_flag=family)
            ip = _canonical_ip(body)
            if code == 200 and ip and ((":" in ip) == (family == "-6")):
                return ip
    return ""


_NAT_IPV4 = tuple(map(ipaddress.ip_network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10")))


def _local_interface_addresses():
    _, lines, _ = run_cmd(["ip", "-o", "addr", "show", "scope", "global"], timeout=3)
    values = re.findall(r"\binet6?\s+([^/\s]+)", lines)
    if not values:
        _, lines, _ = run_cmd(["hostname", "-I"], timeout=3)
        values = lines.split()
    if not values:
        # Route lookups find the source address without transmitting a datagram.
        for af, endpoint in ((socket.AF_INET, ("1.1.1.1", 53)),
                             (socket.AF_INET6, ("2606:4700:4700::1111", 53, 0, 0))):
            try:
                with socket.socket(af, socket.SOCK_DGRAM) as sock:
                    sock.connect(endpoint)
                    values.append(sock.getsockname()[0])
            except OSError:
                pass
    addresses = []
    for value in values:
        ip = _canonical_ip(value.split("%", 1)[0])
        if ip:
            addr = ipaddress.ip_address(ip)
            if not (addr.is_loopback or addr.is_link_local or addr.is_unspecified or addr.is_multicast):
                addresses.append(addr)
    return addresses


def detect_network_environment(raw_ip, ip_family, *, public_ips=None):
    if public_ips is None:
        preferred = _canonical_ip(raw_ip)
        ip_family = ip_family or ("IPv6" if ":" in preferred else "IPv4" if preferred else None)
        with ThreadPoolExecutor(max_workers=2) as pool:
            v4 = pool.submit(_detect_public_ip, "-4") if ip_family != "IPv4" or not preferred else None
            v6 = pool.submit(_detect_public_ip, "-6") if ip_family != "IPv6" or not preferred else None
            public_ipv4, public_ipv6 = v4.result() if v4 else preferred, v6.result() if v6 else preferred
    else:
        public_ipv4, public_ipv6 = public_ips
    local_v4 = [addr for addr in _local_interface_addresses() if addr.version == 4]
    has_ipv4, has_ipv6 = bool(public_ipv4), bool(public_ipv6)
    nat = bool(has_ipv4 and local_v4 and ipaddress.ip_address(public_ipv4) not in local_v4
               and all(any(addr in net for net in _NAT_IPV4) for addr in local_v4))
    mode = ("NAT IPv4 + IPv6" if has_ipv6 else "NAT IPv4") if nat else (
        "Public Dual-Stack" if has_ipv4 and has_ipv6 else "Public IPv4" if has_ipv4 else
        "IPv6-Only" if has_ipv6 else "Offline/Restricted")
    return dict(has_ipv4=has_ipv4, has_ipv6=has_ipv6, nat_detected=nat, network_mode=mode)


def _urllib_open(url, timeout, family_flag=None, headers=None, follow=True, data=None):
    class SecureRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if req.type == "https" and not newurl.startswith("https://"):
                return None
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    handlers = [SecureRedirect()] if follow else []
    if not follow:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None

        handlers.append(NoRedirect())
    if family_flag:
        family = socket.AF_INET6 if family_flag == "-6" else socket.AF_INET

        def create_connection(address, timeout, source_address=None):
            last_error = None
            for af, socktype, proto, _, sockaddr in socket.getaddrinfo(*address, family, socket.SOCK_STREAM):
                sock = socket.socket(af, socktype, proto)
                try:
                    sock.settimeout(timeout)
                    if source_address:
                        sock.bind(source_address)
                    sock.connect(sockaddr)
                    return sock
                except OSError as error:
                    sock.close()
                    last_error = error
            raise last_error or OSError("No address for selected IP family")

        def factory(connection_type):
            def connection(host, **kwargs):
                conn = connection_type(host, **kwargs)
                conn._create_connection = create_connection
                return conn
            return connection

        class FamilyHTTP(urllib.request.HTTPHandler):
            def http_open(self, request):
                return self.do_open(factory(http.client.HTTPConnection), request)

        class FamilyHTTPS(urllib.request.HTTPSHandler):
            def https_open(self, request):
                return self.do_open(factory(http.client.HTTPSConnection), request, context=self._context)

        handlers.extend((urllib.request.ProxyHandler({}), FamilyHTTP(), FamilyHTTPS()))
    opener = urllib.request.build_opener(*handlers)
    request = urllib.request.Request(url, data=data, headers={"User-Agent": "DiskQuality/1.2.0", **(headers or {})})
    return opener.open(request, timeout=timeout)


def _urllib_fetch(url, timeout, family_flag, headers, follow, data=None, include_headers=False):
    try:
        try:
            response = _urllib_open(url, timeout, family_flag, headers, follow, data)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            prefix = str(response.headers) if include_headers else ""
            return response.code, prefix + response.read(8 * 1024**2).decode("utf-8", "replace"), response.geturl()
    except (OSError, http.client.HTTPException, ValueError):
        return 0, "", url


def _curl_fetch(url, timeout=7, family_flag="-4", headers=None, follow=True):
    if not shutil.which("curl"):
        return _urllib_fetch(url, timeout, family_flag, headers, follow)
    cmd = ["curl", "-q", "--proto", "=https" if url.startswith("https:") else "=http,https", "--max-filesize", "4194304", "-sS", "-m", str(timeout), "--compressed"]
    if family_flag:
        cmd.extend((family_flag, "--noproxy", "*"))
    if follow:
        cmd.append("-L")
    for key, value in (headers or {}).items():
        cmd.extend(("-H", f"{key}: {value}"))
    marker = "DiskQuality-HTTP:"
    cmd.extend(("-w", f"\n{marker}%{{http_code}}\n%{{url_effective}}", url))
    rc, output, _ = run_cmd(cmd, timeout=timeout + 2)
    if rc != 0:
        return 0, "", url
    body, separator, metadata = output.rpartition(marker)
    code, _, effective_url = metadata.partition("\n")
    if not separator or not code.isdigit():
        return 0, "", url
    return int(code), body.rstrip("\n"), effective_url or url


def _trace_country(body):
    match = re.search(r"^loc=([A-Z]{2})\s*$", body, re.M | re.I)
    return match.group(1).upper() if match else ""


def unlock_score(probes):
    """Use the report's actual denominator, including legacy ok-only records."""
    counts = Counter(_platform_state(p) for p in probes)
    passed, limited = counts["pass"], counts["restricted"]
    total = len(probes)
    points = passed + limited * 0.5
    pct = (Decimal(points) * 100 / max(total, 1)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return dict(unlock_points=points, unlock_total=total, unlock_score_display=f"{points:.1f}/{total}",
                unlock_pct=float(pct), passed_count=passed, restricted_count=limited,
                denied_count=total - passed - limited, **({"unlock_score_14": points} if total == 14 else {}))


def _media_fetch(url, family, deadline, headers=None, data=None, options=(), follow=True):
    remaining = deadline - time.monotonic()
    if remaining < 0.05:
        return 0, "", url
    headers = {"User-Agent": CHROME_HEADERS["User-Agent"], **(headers or {})}
    if not shutil.which("curl"):
        # A separate interpreter bounds DNS resolution and slow reads too.
        headers.pop("Accept-Encoding", None)
        payload = dict(url=url, timeout=remaining, family_flag=family, headers=headers,
                       follow=follow and data is None, data=data, include_headers="-i" in options)
        try:
            result = subprocess.run([sys.executable, "-IB", __file__, "--media-worker"],
                                    input=json.dumps(payload).encode(), timeout=remaining, check=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            return tuple(json.loads(result.stdout))
        except (OSError, ValueError, subprocess.SubprocessError):
            return 0, "", url
    cmd = ["curl", "-q", "-s", "--compressed", "--noproxy", "*", "--proto", "=https",
           "--max-time", str(round(remaining, 3)), "--max-filesize", "8388608", "--max-redirs", "5"]
    if family:
        cmd.append(family)
    if data is None and follow:
        cmd.append("-L")
    elif data is not None:
        cmd.extend(["--data-binary", "@-"])
    for k, v in headers.items():
        cmd.extend(["-H", f"{k}: {v}"])
    cmd.extend([*options, "-w", "\n%{http_code}\n%{url_effective}", url])
    try:
        result = subprocess.run(cmd, input=data.encode() if data else None, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=remaining, check=True)
        body, code, effective = result.stdout.decode("utf8", "replace").rsplit("\n", 2)
        return int(code), body, effective
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0, "", url


def _platform_probe(name, url, family_flag):
    # All requests for one service share a single wall-clock budget.
    deadline = time.monotonic() + 7.8
    code, region = 0, ""

    resolve = ()
    if name == "Reddit" and family_flag == "-6":
        for host in ("reddit.com", "dualstack.reddit.map.fastly.net"):
            try:
                reply = subprocess.run(["getent", "ahostsv6", host], timeout=1, check=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                address = ipaddress.IPv6Address(reply.stdout.split()[0].decode())
                if address.ipv4_mapped is None:
                    resolve = ("--resolve", f"www.reddit.com:443:[{address}]")
                    break
            except (OSError, subprocess.SubprocessError, IndexError, ValueError):
                continue

    def fetch(target=url, **kwargs):
        if resolve:
            kwargs["options"] = (*kwargs.get("options", ()), *resolve)
        return _media_fetch(target, family_flag, deadline, **kwargs)

    def match(pattern, text):
        found = re.search(pattern, text, re.I)
        return found[1] if found else ""

    def country(key, body):
        return match(r'"' + key + r'"\s*:\s*"([a-z]{2})"', body)

    def finish(state="denied", detail=""):
        rc = region.upper() if isinstance(region, str) and re.fullmatch("[a-zA-Z]{2}", region) else ""
        return dict(service=name, state=state, ok=state == "pass", code=code, region=rc,
                    detail=detail or {"pass": "Unlocked", "restricted": "Limited", "denied": "Blocked" if code else "Failed"}[state])

    def check(ok):
        return finish("pass" if ok else "denied")

    try:
        if name == "Disney+":
            key = "ZGlzbmV5JmJyb3dzZXImMS4wLjA.Cu56AgSfBTDag5NiRA81oLHkDZfu5L3CKadnefEAY84"
            auth = {"Authorization": "Bearer " + key}
            code, body, _ = fetch(headers={**auth, "Content-Type": "application/json; charset=UTF-8"},
                                  data='{"deviceFamily":"browser","applicationRuntime":"chrome","deviceProfile":"windows","attributes":{}}')
            assertion = json.loads(body)["assertion"]
            api = "https://disney.api.edge.bamgrid.com/"
            code, body, _ = fetch(api + "token", headers=auth, data="grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Atoken-exchange&latitude=0&longitude=0&platform=browser&subject_token=" + urllib.parse.quote(assertion, safe="") + "&subject_token_type=urn%3Abamtech%3Aparams%3Aoauth%3Atoken-type%3Adevice")
            if "forbidden-location" in body or "403 ERROR" in body:
                return finish()
            token = json.loads(body)["refresh_token"]
            payload = {"query": "mutation refreshToken($input: RefreshTokenInput!) { refreshToken(refreshToken: $input) { activeSession { sessionId } } }",
                       "variables": {"input": {"refreshToken": token}}}
            code, body, _ = fetch(api + "graph/v1/device/graphql", headers={"Authorization": key}, data=json.dumps(payload))
            session = json.loads(body)["extensions"]["sdk"]["session"]
            region = session["location"]["countryCode"]
            if region == "JP":
                return finish("pass")
            preview_code, _, preview = fetch("https://disneyplus.com")
            if not region or not preview_code or ("preview" in preview and "unavailable" in preview):
                return finish()
            return finish({True: "pass", False: "restricted"}[session["inSupportedLocation"]])

        if name == "Netflix":
            pages = []
            for title in ("81280792", "70143836"):
                code, body, _ = fetch(url + title, options=("--tlsv1.3",))
                if not body or code >= 400:
                    return finish()
                region = match(r'"id"\s*:\s*"([A-Z]{2})"[^{}]*"countryName"', body) or region
                pages.append("Oh no!" in body)
            return finish("restricted", "Originals") if all(pages) else finish("pass")

        if name == "ChatGPT":
            browser = {"User-Agent": CHROME_HEADERS["User-Agent"].replace("136.", "119.") + " Edg/119.0.0.0",
                       "Accept-Language": "zh-CN,zh;q=0.9", "sec-ch-ua-mobile": "?0",
                       "sec-ch-ua-platform": '"Windows"', "sec-ch-ua": '"Microsoft Edge";v="119", "Chromium";v="119", "Not?A_Brand";v="24"'}
            headers = {**browser, "Authorization": "Bearer null", "Content-Type": "application/json",
                       "Sec-Fetch-Dest": "empty", "Sec-Fetch-Mode": "cors", "Sec-Fetch-Site": "same-site",
                       "Origin": "https://platform.openai.com", "Referer": "https://platform.openai.com/"}
            code, body, _ = fetch(headers=headers, follow=False)
            app_code, app_body, _ = fetch("https://ios.chat.openai.com/", follow=False, headers={**CHROME_HEADERS, **browser, "Sec-Fetch-User": "?1", "Upgrade-Insecure-Requests": "1"})
            # Match the fork’s body markers. The iOS endpoint may return 403 without a VPN marker.
            web = bool(code) and "unsupported_country" not in body
            if "unsupported_country" in body:
                web = fetch("https://chatgpt.com/favicon.ico", follow=False, headers={
                    **headers, "Origin": "https://chatgpt.com", "Referer": "https://chatgpt.com/"
                })[0] not in (0, 403)
            app = bool(app_code) and "VPN" not in app_body
            region = _trace_country(fetch("https://chat.openai.com/cdn-cgi/trace")[1])
            if family_flag == "-6" and not code and app:
                return finish("pass")
            if web != app:
                return finish("restricted", "Web only" if web else "App only")
            return check(web and app)

        if name == "Claude":
            region = _trace_country(fetch("https://claude.ai/cdn-cgi/trace")[1])
            code, body, _ = fetch()
            return check(code in (200, 400, 401, 405) and "unsupported_country" not in body.lower()
                         and region not in ("CN", "HK", "MO", "RU", "BY", "KP", "IR", "SY", "CU"))

        if name in ("Spotify", "DAZN"):
            if name == "Spotify":
                code, body, _ = fetch(data="birth_day=11&birth_month=11&birth_year=2000&collect_personal_info=undefined&creation_flow=&creation_point=https%3A%2F%2Fwww.spotify.com%2Fhk-en%2F&displayname=test&gender=male&iagree=1&key=a1e486e2729f46d6bb368d6b2bcda326&platform=www&referrer=&send-email=0&thirdpartyemail=0&identifier_token=AgE6TUhGOFRg")
                region = country("country", body)
                status = json.loads(body)["status"]
                if status != 320:
                    return check(status in (1, 311))
                home = "https://open.spotify.com/"
            else:
                home = "https://www.dazn.com/"
                code, body, _ = fetch(headers={"Content-Type": "application/json", "Origin": home[:-1], "Referer": home},
                                      data='{"LandingPageKey":"generic","Languages":"en","Platform":"web","PlatformAttributes":{},"Manufacturer":"","PromoCode":"","Version":"2"}')
                region = country("GeolocatedCountry", body)
                allowed = match(r'"isAllowed"\s*:\s*(true|false)', body)
                if allowed or code != 403:
                    return check(allowed == "true")
            return finish("restricted" if fetch(home)[0] == 200 else "denied")

        headers = dict(CHROME_HEADERS)
        if name == "TikTok":
            headers = {}
        if name == "YouTube":
            headers = {"Accept-Language": "en", "Cookie": "YSC=BiCUU3-5Gdk; CONSENT=YES+cb.20220301-11-p0.en+FX+700; GPS=1; VISITOR_INFO1_LIVE=4VwPMkB7W5A; PREF=tz=Asia.Shanghai; _gcl_au=1.1.1809531354.1646633279"}
        code, body, effective = fetch(headers=headers, options=("-i",) if name == "Quora" else ())
        if name == "Reddit":
            pattern = r'country="([A-Z]{2})"'
            region = match(pattern, body) or country("countryCode", body)
            blocked = re.search("blocked by network security|whoa there", body, re.I)
            state = "pass" if code == 200 and not blocked else "denied"
            if blocked or code in (403, 429):
                login, page, _ = fetch(url + "login/", headers=headers)
                if login == 200 and "blocked by network security" not in page.lower():
                    state = "restricted"
            if not region and state != "denied":
                region = match(pattern, fetch(url + "svc/shreddit/reddit-chat", headers={"Referer": url})[1])
            return finish(state, "Login only" if state == "restricted" else "")
        if name == "Quora":
            challenge = re.search(r"cf-mitigated:\s*challenge|Just a moment", body, re.I)
            if code in (403, 503) and challenge:
                return finish("restricted", "Challenge")
            return check(code == 200 and not challenge)
        if name == "Twitch":
            if re.search("not available in your (region|country)|access denied|geo-blocked", body, re.I):
                return finish()
            if code == 429:
                return finish("restricted")
            client = match(r'clientId="([a-z0-9]+)"', body)
            if code != 200 or "window.__twilight" not in body or not client:
                return finish()
            code, body, _ = fetch("https://gql.twitch.tv/gql", data='{"query":"{ requestInfo { countryCode } }"}',
                                  headers={"Client-ID": client, "Content-Type": "application/json", "Origin": url[:-1], "Referer": url})
            if code in (401, 403, 429, 451):
                return finish("restricted")
            region = json.loads(body)["data"]["requestInfo"]["countryCode"]
            return check(code == 200 and isinstance(region, str) and re.fullmatch("[A-Za-z]{2}", region))
        if name == "TikTok":
            target = url
            if "Please wait..." in body:
                target += "explore"
                code, body, _ = fetch(target)
            region = country("region", body)
            if not region:
                code, body, _ = fetch(target, headers={**CHROME_HEADERS, "Accept-Language": "en", "Accept-Encoding": "gzip"})
                region = country("region", body)
                return finish("restricted" if code == 200 and region else "denied")
            return check(code == 200)
        if code != 200:
            return finish()
        if name == "YouTube":
            region = country("contentRegion", body)
            return check("www.google.cn" not in body and "Premium is not available in your country" not in body and "ad-free" in body)
        if name == "AmazonPV":
            region = country("currentTerritory", body)
            return check(region)
        if name == "Gemini":
            region = match(r',2,1,200,"([a-z]{2})"', body)
            return check("/faq" not in effective and "unavailable" not in effective and
                         not re.search("not available in your country|isn.?t supported in your country", body, re.I))
        if name == "Max":
            region = match(r'/([a-z]{2})/[a-z]{2}', urllib.parse.urlsplit(effective).path)
            codes = set(re.findall(r'"countryCode":"([A-Z]{2})"', body))
            if not region and len(codes) == 1:
                region = codes.pop()
            return check("geo-availability" not in effective and
                         not re.search("not available in your region|Max is not available", body, re.I))
    except (ValueError, KeyError, TypeError, RecursionError, AttributeError):
        return finish("denied", "Failed")
    return finish()


def _dnsbl_lookup(raw_ip, label, zone):
    reverse_ip = ".".join(reversed(raw_ip.split(".")))
    try:
        answer = socket.gethostbyname(f"{reverse_ip}.{zone}")
    except socket.gaierror as err:
        if err.errno in (socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME)):
            return False, ""
        return False, f"{label} (DNS error)"
    except OSError:
        return False, f"{label} (DNS error)"
    codes = range(2, 12) if label == "Spamhaus" else (2,)
    if answer in {f"127.0.0.{code}" for code in codes}:
        return True, ""
    if answer.startswith("127.255."):
        return False, f"{label} (Open DNS)"
    return False, f"{label} (unexpected DNS reply)"


def _smtp_open(family_flag):
    family = socket.AF_INET if family_flag == "-4" else socket.AF_INET6
    try:
        _, socktype, proto, _, addr = socket.getaddrinfo(
            "gmail-smtp-in.l.google.com", 25, family, socket.SOCK_STREAM)[0]
        with socket.socket(family, socktype, proto) as sock:
            sock.settimeout(4)
            sock.connect(addr)
        return True
    except (OSError, IndexError):
        return False


def run_ip_quality_tests(public_ip=None, network_env=None):
    """Probe a single public address and keep that address out of the report."""
    raw_ip = _detect_public_ip() if public_ip is None else _canonical_ip(public_ip)
    ip_family = ("IPv6" if ":" in raw_ip else "IPv4") if raw_ip else None
    family_flag = {"IPv4": "-4", "IPv6": "-6"}.get(ip_family)
    meta = {"asn": "Unknown", "org": "Unknown", "location": "Unknown", "hosting": "Unknown",
            "native_type": "Unknown", "ping0_geo": "N/A"}
    risk_sources = []
    votes = set()

    def add(api, raw, score, weight):
        risk_sources.append({"api": api, "raw": raw, "score": score, "weight": weight})

    def score(value):
        value = _num(value)
        return max(0, min(100, int(value))) if value is not None else None

    def request(url):
        code, body, _ = _curl_fetch(url, family_flag=family_flag)
        return body if code == 200 else ""

    def decoded(body, ip_key="ip"):
        try:
            data = _mapping(json.loads(body))
        except (ValueError, RecursionError):
            return {}
        return data if ip_key not in data or _canonical_ip(data[ip_key]) == raw_ip else {}

    def location(*parts):
        return ", ".join(str(part) for part in parts if part) or "Unknown"

    urls = {
        "ippure": "https://my.ippure.com/v1/info",
        "ipinfo": f"https://ipinfo.io/{raw_ip}/json",
        "ip2location": f"https://api.ip2location.io/?ip={raw_ip}",
        "ping0": "https://ping0.cc/geo/jsonp/check",
        "proxycheck": f"https://proxycheck.io/v2/{raw_ip}?vpn=1&asn=1&risk=1",
        "scamalytics": f"https://scamalytics.com/ip/{raw_ip}",
    }
    # The free endpoint is HTTP-only. Keep raw addresses off cleartext links by default.
    if os.getenv("DQ_ALLOW_HTTP_IP_API") == "1":
        urls["ip-api"] = f"http://ip-api.com/json/{raw_ip}?fields=status,countryCode,regionName,city,isp,org,as,hosting,proxy,mobile"

    with ThreadPoolExecutor(max_workers=26) as pool:
        probes = [pool.submit(_platform_probe, name, url, family_flag) for name, url in UNLOCK_PROBES]
        sources = {key: pool.submit(request, url) for key, url in urls.items()} if raw_ip else {}
        dns_tasks = [(label, pool.submit(_dnsbl_lookup, raw_ip, label, zone))
                     for label, zone in DNSBL_ZONES] if ip_family == "IPv4" else []
        smtp = pool.submit(_smtp_open, family_flag) if family_flag else None
        responses = {key: task.result() for key, task in sources.items()}
        dns_results = [(label, *task.result()) for label, task in dns_tasks]
        probes = [task.result() for task in probes]
        p25_open = smtp.result() if smtp else False

    ipp = decoded(responses.get("ippure", ""))
    if ipp.get("asn"):
        meta["asn"] = "AS" + re.sub(r"^AS", "", str(ipp["asn"]), flags=re.I)
    if ipp.get("asOrganization"):
        meta["org"] = str(ipp["asOrganization"])
    ipp_cc = str(ipp.get("countryCode") or "").upper()
    meta["location"] = location(ipp_cc, ipp.get("region"), ipp.get("city"))
    is_res = ipp.get("isResidential")
    is_bc = ipp.get("isBroadcast")
    if isinstance(is_res, bool):
        votes.add("residential" if is_res else "datacenter")
        native = "住宅/Residential" if is_res else "机房/Datacenter"
        if isinstance(is_bc, bool):
            native += " · " + ("广播/Broadcast" if is_bc else "原生/Native")
        meta["native_type"] = native
    ip_score = score(ipp.get("fraudScore"))
    if ip_score is not None:
        add("IPPure", f"{ip_score} ({meta['native_type']})", ip_score, 0.25)

    ipinfo = decoded(responses.get("ipinfo", ""))
    org_parts = str(ipinfo.get("org") or "").split(maxsplit=1)
    if meta["asn"] == "Unknown" and org_parts:
        meta["asn"] = org_parts[0]
    if meta["org"] == "Unknown" and len(org_parts) == 2:
        meta["org"] = org_parts[1]
    if meta["location"] == "Unknown":
        meta["location"] = location(ipinfo.get("country"), ipinfo.get("region"), ipinfo.get("city"))

    ip2 = decoded(responses.get("ip2location", ""))
    ip2_cc = str(ip2.get("country_code") or "").upper()
    if isinstance(ip2.get("is_proxy"), bool):
        proxy = ip2["is_proxy"]
        add("IP2Location", "Proxy" if proxy else "Clean(0)", 75 if proxy else 0, 0.15)

    geo = re.findall(r'"([^"]*)"', responses.get("ping0", ""))
    reference_country = ipp_cc or ip2_cc
    if len(geo) >= 5 and _canonical_ip(geo[0]) == raw_ip:
        country = geo[4].upper()
        meta["ping0_geo"] = f"{geo[1]} ({geo[2]} · {country})"
        if reference_country and country:
            mismatch = country != reference_country
            add("ping0.cc", f"{country}/{'Mismatch(35)' if mismatch else 'Consistent(0)'}",
                35 if mismatch else 0, 0.10)

    pc = decoded(responses.get("proxycheck", ""))
    pc_info = next((_mapping(value) for key, value in pc.items() if _canonical_ip(key) == raw_ip), {})
    pc_type = str(pc_info.get("type") or "")
    if re.search(r"hosting|datacenter|data center|vpn|proxy|tor\b", pc_type, re.I):
        votes.add("datacenter")
    elif re.search(r"residential|\bisp\b|mobile|wireless|clean", pc_type, re.I):
        votes.add("residential")
    pc_score = score(pc_info.get("risk"))
    if pc_score is not None:
        add("ProxyCheck", f"{pc_score} ({pc_type or 'Unknown'})", pc_score, 0.20)

    scam = responses.get("scamalytics", "")
    scam_match = re.search(r'"score"\s*:\s*"?(\d+)', scam)
    if scam_match:
        scam_score = score(scam_match.group(1))
        scam_risk = re.search(r'"risk"\s*:\s*"([^"]+)"', scam)
        add("Scamalytics", f"{scam_score} ({scam_risk.group(1) if scam_risk else 'Unknown'})", scam_score, 0.15)

    ip_api = decoded(responses.get("ip-api", ""), "query")
    if ip_api.get("status") == "success":
        if meta["location"] == "Unknown":
            meta["location"] = location(ip_api.get("countryCode"), ip_api.get("regionName"), ip_api.get("city"))
        if meta["asn"] == "Unknown" and ip_api.get("as"):
            meta["asn"] = ip_api["as"].split(maxsplit=1)[0]
        if meta["org"] == "Unknown":
            meta["org"] = ip_api.get("org") or ip_api.get("isp") or "Unknown"
        flags = [key for key in ("hosting", "proxy", "mobile") if ip_api.get(key) is True]
        if isinstance(ip_api.get("hosting"), bool) and isinstance(ip_api.get("proxy"), bool):
            meta["hosting"] = "/".join(flags) if flags else "clean/residential"
            votes.add("datacenter" if ip_api["proxy"] or ip_api["hosting"] else "residential")
            ip_api_score = 80 if ip_api["proxy"] else 30 if ip_api["hosting"] else 5
            add("ip-api", f"{meta['hosting']}({ip_api_score})", ip_api_score, 0.10)

    dnsbl_hits = [label for label, hit, _ in dns_results if hit]
    dnsbl_skipped = [skip for _, _, skip in dns_results if skip]
    dnsbl_checked = len(dns_results) - len(dnsbl_skipped)
    if dnsbl_checked:
        bl_score = min(100, int(round(len(dnsbl_hits) * 100.0 / dnsbl_checked)))
        bl_detail = f"({', '.join(dnsbl_hits)})" if dnsbl_hits else "Clean"
        add("DNSBL", f"{len(dnsbl_hits)}/{dnsbl_checked} {bl_detail}", bl_score, 0.08)

    comp_risk = 0.0
    if risk_sources:
        outlier = max(risk_sources, key=lambda source: source["score"])
        if len(risk_sources) >= 4 and outlier["score"] - median(row["score"] for row in risk_sources) > 45:
            outlier["weight"] *= 0.5
        comp_risk = round(sum(row["score"] * row["weight"] for row in risk_sources)
                          / sum(row["weight"] for row in risk_sources), 1)
    comp_tier = "low" if comp_risk <= 25 else "mid" if comp_risk <= 55 else "high"
    fallback = str(ipinfo.get("country") or reference_country).upper()
    for probe in probes:
        if not probe["region"] and probe["service"] in ("Reddit", "Spotify", "Quora", "Claude", "Gemini", "Max", "DAZN", "Twitch") and re.fullmatch("[A-Z]{2}", fallback):
            probe["region"] = fallback
            probe["region_source"] = "ip"
            if probe["service"] == "Claude" and fallback in ("CN", "HK", "MO", "RU", "BY", "KP", "IR", "SY", "CU"):
                probe.update(state="denied", ok=False, detail="Blocked")
    scores = unlock_score(probes)
    denial_pct = round(100 - scores["unlock_pct"], 1)
    risk = "low" if denial_pct < 15 else "mid" if denial_pct <= 40 else "high"
    return {
        **(network_env if network_env is not None else detect_network_environment(raw_ip, ip_family)),
        "meta": meta, "ip_family": ip_family, "type_consensus": "mixed" if len(votes) > 1 else next(iter(votes), "unknown"),
        "probes": probes, **scores, "total_probes": len(probes),
        "denial_pct": denial_pct, "risk": risk, "port25_open": p25_open,
        "composite_risk": comp_risk, "composite_tier": comp_tier,
        "risk_sources": [{key: row[key] for key in ("api", "raw", "score")} for row in risk_sources],
        "dnsbl_hits": dnsbl_hits, "dnsbl_total": len(DNSBL_ZONES),
        "dnsbl_checked": dnsbl_checked, "dnsbl_skipped": dnsbl_skipped,
    }


def run_metadata_bench(work_dir):
    mdir = os.path.join(work_dir, "meta_10k")
    os.makedirs(mdir, exist_ok=True)
    payload, n = b"0" * 4096, 10000
    try:
        t0 = time.perf_counter()
        for i in range(n):
            with open(os.path.join(mdir, f"f{i}"), "wb") as f: f.write(payload)
        tc = time.perf_counter() - t0
        t0 = time.perf_counter()
        for i in range(n): os.stat(os.path.join(mdir, f"f{i}"))
        ts = time.perf_counter() - t0
        t0 = time.perf_counter()
        for i in range(n):
            with open(os.path.join(mdir, f"f{i}"), "rb") as f: _ = f.read()
        tr = time.perf_counter() - t0
        t0 = time.perf_counter()
        for i in range(n): os.unlink(os.path.join(mdir, f"f{i}"))
        td = time.perf_counter() - t0
    finally:
        shutil.rmtree(mdir, ignore_errors=True)
    return {
        "files": n,
        "create_fps": round(n / max(tc, 1e-6), 1), "stat_fps": round(n / max(ts, 1e-6), 1),
        "read_fps": round(n / max(tr, 1e-6), 1), "delete_fps": round(n / max(td, 1e-6), 1),
    }


def parse_iostat_minutes(log_path, dev_short, seq_minutes, mount_dev="", duration=None):
    """Header-aware iostat -dxm parser compatible with both sysstat 11.x and 12.x."""
    if not os.path.exists(log_path): return []
    col_map = {}
    devices = {dev_short: [], os.path.basename(mount_dev): []}
    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.split()
            if not parts: continue
            if parts[0] == "Device" or parts[0] == "Device:":
                col_map = {h.lower(): idx for idx, h in enumerate(parts[1:])}
                continue
            if col_map and parts[0] in devices:
                try:
                    vals = [float(x) for x in parts[1:]]
                    def value(column):
                        idx = col_map.get(column)
                        return vals[idx] if idx is not None else 0.0
                    devices[parts[0]].append((
                        value("r/s"), value("rmb/s") if "rmb/s" in col_map else value("rkb/s") / 1024,
                        value("w/s"), value("wmb/s") if "wmb/s" in col_map else value("wkb/s") / 1024,
                        value("w_await") if "w_await" in col_map else value("await"), value("%util"),
                    ))
                except (ValueError, IndexError):
                    pass
    samples = devices[dev_short] or devices[os.path.basename(mount_dev)]
    # iostat -y reports completed five-second intervals. Fio startup and
    # shutdown may outlast the requested workload by several intervals.
    if duration is not None:
        samples = samples[:int(duration // 5)]
    minutes = []
    for i in range(0, len(samples), 12):
        chunk = samples[i:i + 12]
        if not chunk: continue
        m_idx = len(minutes) + 1
        n = len(chunk)
        writes = sum(r[2] for r in chunk)
        minutes.append({
            "sample_seconds": n * 5,
            "min": m_idx, "is_seq": m_idx <= seq_minutes,
            "r_s": round(sum(r[0] for r in chunk) / n, 1),
            "r_mb": round(sum(r[1] for r in chunk) / n, 2),
            "w_s": round(sum(r[2] for r in chunk) / n, 1),
            "w_mb": round(sum(r[3] for r in chunk) / n, 2),
            "w_await": round(sum(r[4] * r[2] for r in chunk) / writes, 2) if writes else 0.0,
            "util": round(sum(r[5] for r in chunk) / n, 1),
        })
    return minutes


def _parse_diskstats(text, devices):
    """Return read/write operations, 512-byte sectors, write latency and busy time counters."""
    snapshot = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 14 or parts[2] not in devices:
            continue
        try:
            snapshot[parts[2]] = tuple(int(parts[index]) for index in (3, 5, 7, 9, 10, 12))
        except ValueError:
            continue
    return snapshot


def _diskstats_minutes(samples, is_seq, duration=None):
    buckets = {}
    for started, ended, delta in samples:
        elapsed = ended - started
        if duration is not None:
            ended = min(ended, duration)
        minute = int(started // 60)
        # Split an interval that straddles a minute; counters cover the whole interval.
        while started < ended:
            stop = min(ended, (minute + 1) * 60)
            overlap = stop - started
            totals = buckets.setdefault(minute, [0.0] * 7)
            totals[0] += overlap
            for index, value in enumerate(delta, 1):
                totals[index] += value * overlap / elapsed
            started = stop
            minute += 1
    return [dict(min=minute + 1, is_seq=is_seq, sample_seconds=round(sec, 2), r_s=round(reads / sec, 1),
                 r_mb=round(read_sectors / 2048 / sec, 2), w_s=round(writes / sec, 1),
                 w_mb=round(write_sectors / 2048 / sec, 2),
                 w_await=round(write_ms / writes, 2) if writes else 0.0,
                 util=round(min(100.0, busy_ms / sec / 10), 1))
            for minute, (sec, reads, read_sectors, writes, write_sectors, write_ms, busy_ms)
            in sorted(buckets.items())]


@contextmanager
def _sample_iostat(log_path, dev_short, mount_dev, is_seq, duration):
    timeline = []
    devices = [dev for dev in dict.fromkeys((dev_short, os.path.basename(mount_dev))) if dev]
    if not devices:
        yield timeline
        return
    zero = time.monotonic()
    initial = _parse_diskstats(_read_text("/proc/diskstats"), devices)
    chosen = next((dev for dev in devices if dev in initial), None)
    stop = threading.Event()
    samples = []

    def sample():
        previous, stamp = initial[chosen], 0.0
        while True:
            finished = stop.wait(min(5, max(0, duration - stamp)))
            elapsed = time.monotonic() - zero
            current = _parse_diskstats(_read_text("/proc/diskstats"), devices).get(chosen)
            if current is not None and elapsed - stamp >= 0.1:
                delta = tuple(new - old for new, old in zip(current, previous))
                if all(value >= 0 for value in delta):
                    samples.append((stamp, elapsed, delta))
                previous, stamp = current, elapsed
            if finished or elapsed >= duration:
                return

    sampler = threading.Thread(target=sample, daemon=True) if chosen else None
    if sampler:
        sampler.start()
    proc = None
    try:
        if dev_short and shutil.which("iostat"):
            with open(log_path, "w", encoding="utf-8") as log:
                try:
                    proc = subprocess.Popen(
                        ["iostat", "-dxmy", dev_short, "5"], stdout=log, stderr=subprocess.STDOUT,
                        env={**os.environ, "LC_ALL": "C"}, start_new_session=True,
                    )
                    _ACTIVE_PROCS.add(proc)
                except OSError:
                    pass
        yield timeline
    finally:
        stop.set()
        if sampler:
            sampler.join()
        try:
            if proc and proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        finally:
            if proc:
                _ACTIVE_PROCS.discard(proc)
        parsed = parse_iostat_minutes(log_path, dev_short, math.inf if is_seq else 0, mount_dev, duration)
        # A final iostat write may race termination. Prefer the more complete series.
        fallback = _diskstats_minutes(samples, is_seq, duration)
        def coverage(points):
            return sum(point["sample_seconds"] for point in points)
        timeline.extend(fallback if coverage(fallback) > coverage(parsed) + 0.1 else parsed or fallback)


def _endurance_summary(timeline):
    # A short last bucket remains visible but cannot stand in for a full minute.
    rates = [_num(point.get("w_mb")) for point in timeline
             if point.get("is_seq") is True and (_num(point.get("sample_seconds", 60)) or 0) >= 59.9]
    rates = [rate for rate in rates if rate is not None]
    initial = rates[:2 if len(rates) >= 4 else 1]
    steady = rates[-2:] if len(rates) >= 3 else rates[1:]
    initial_w_mb = sum(initial) / len(initial) if initial else None
    steady_w_mb = sum(steady) / len(steady) if steady else None
    retention = round(steady_w_mb / initial_w_mb * 100.0, 1) if initial_w_mb and steady_w_mb is not None else None
    return {
        "initial_w_mb": round(initial_w_mb, 2) if initial_w_mb is not None else None,
        "steady_w_mb": round(steady_w_mb, 2) if steady_w_mb is not None else None,
        "retention_pct": retention,
        "slc_drop_detected": retention is not None and retention < 65.0 and initial_w_mb >= 100.0,
    }


_ANSI_ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-_])")
_SGR = re.compile(r"(\x1b\[[0-9;]*m)")
_XML_INVALID = re.compile(r"[\x00-\x08\x0a-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]")
REPORT_PAGES = ("full", "overview", "disk", "endurance", "netip", "meta")
_RADAR_KEYS = ("s_seq", "s_4k", "s_lat", "s_conc", "s_sust", "s_meta")


def strip_ansi(s):
    return _ANSI_ESCAPE.sub("", s)


def _char_width(ch):
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def _vis_width(s):
    return sum(map(_char_width, strip_ansi(s)))


_WRAP_SEPARATOR = re.compile(r" [|·](?= )|,(?= )")
_WRAP_SLASH = re.compile(r"(?<![:/])/(?!/)")


def _wrap_vis(text, max_cols):
    """Wrap by terminal cells, closing and restoring SGR styles at line breaks."""
    if max_cols < 2:
        raise ValueError("Wrapping requires at least two columns")
    text = str(text).replace("\t", "    ").replace("\r\n", "\n").replace("\r", "\n")
    text = _ANSI_ESCAPE.sub(lambda m: m[0] if _SGR.fullmatch(m[0]) else "", text)
    if "\n" not in text and _vis_width(text) <= max_cols:
        return [text]

    lines, style = [], {}
    for raw in text.split("\n"):
        chunks = _SGR.split(raw)
        plain = "".join(chunks[::2])
        marks, offset = {}, 0
        for segment, sgr in zip(chunks[::2], chunks[1::2]):
            offset += len(segment)
            marks.setdefault(offset, []).append(sgr)

        start = 0
        while True:
            end, cols = start, 0
            while end < len(plain) and cols + _char_width(plain[end]) <= max_cols:
                cols += _char_width(plain[end])
                end += 1
            cut = end
            if end < len(plain):
                # Include one lookahead character to recognize a boundary at the margin.
                window = plain[start:end + 1]
                stops = [m.end() for m in _WRAP_SEPARATOR.finditer(window) if m.end() <= end - start]
                space = window.rfind(" ")
                slashes = [m.end() for m in _WRAP_SLASH.finditer(window) if m.end() <= end - start]
                if stops:
                    cut = start + stops[-1]
                elif space > 0 and window[:space].strip():
                    cut = start + space
                elif slashes:
                    cut = start + slashes[-1]
            visible_end = cut
            if cut < len(plain):
                visible_end = start + len(plain[start:cut].rstrip(" "))
                while cut < len(plain) and plain[cut] == " ":
                    cut += 1
            parts = [f"{E}[{';'.join(style.values())}m"] if style else []
            for i in range(start, cut + (cut == len(plain))):
                for sgr in marks.get(i, ()):
                    for code in sgr[2:-1].split(";"):
                        if code in ("", "0"):
                            style.clear()
                        elif code in ANSI_COLOR_MAP or code == "39":
                            style["fg"] = code
                        elif code in ANSI_BG_MAP or code == "49":
                            style["bg"] = code
                        elif code in ("1", "22"):
                            style["bold"] = code
                        elif code in ("4", "24"):
                            style["underline"] = code
                    if i <= visible_end:
                        parts.append(sgr)
                if i < visible_end:
                    parts.append(plain[i])
            if style:
                parts.append(C_RST)
            lines.append("".join(parts))
            if cut == len(plain):
                break
            start = cut
    return lines


def _pad_vis(s, width, align="left"):
    padding = " " * max(0, width - _vis_width(s))
    return padding + s if align == "right" else s + padding


def _num(value):
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def _fmt(value, digits=1, suffix=""):
    value = _num(value)
    return f"{value:.{digits}f}{suffix}" if value is not None else "—"


def _fmt_cell(value, width, digits=1, suffix=""):
    value = _num(value)
    if value is None:
        return "—"
    fixed = f"{value:.{digits}f}{suffix}"
    if len(fixed) <= width:
        return fixed
    for precision in range(width - len(suffix), 1, -1):
        compact = f"{value:.{precision}g}{suffix}".replace("e+", "e")
        if len(compact) <= width:
            return compact
    return f"{value:.1g}{suffix}".replace("e+", "e")


def _tail_ms(value, width=9):
    magnitude = abs(value or 0)
    digits = 2 if magnitude < 100 else 1 if magnitude < 1000 else 0
    return _fmt_cell(value, width, digits, "ms")


def _sparkline(values):
    values = [v for v in map(_num, values) if v is not None]
    if not values:
        return ""
    lo, hi = min(values), max(values)
    if hi == lo:
        return "▄" * len(values)
    # Scale before subtracting so opposite finite extremes cannot overflow.
    scale = max(abs(lo), abs(hi))
    lo, hi = lo / scale, hi / scale
    return "".join("▁▂▃▄▅▆▇█"[round((v / scale - lo) * 7 / (hi - lo))] for v in values)


def _mini_bar(score, max_val=100.0, width=14):
    score, max_val = _num(score), _num(max_val)
    ratio = min(max(0, score), max_val) / max_val if score is not None and max_val and max_val > 0 else 0
    filled = round(ratio * width)
    return "█" * filled + "░" * (width - filled)


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _rows(value):
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def _enabled(data, key):
    # Legacy reports omit the selection map. An explicit false or null flag skips that module.
    return bool(_mapping(data.get("selected")).get(key, True))


def _module(data, key, selection=None):
    return data.get(key) if _enabled(data, selection or key) else None


def _report_lang(data, lang):
    value = str(lang or data.get("lang") or "zh").lower()
    return value if value in I18N else "zh"


def _shown(value):
    return "—" if value is None or value == "" else str(value)


def _storage_summary(topo, plan, zh):
    media = "Hybrid (SSD+HDD)" if topo.get("effective_media") == "Hybrid" else topo.get("effective_media")
    layout_labels = {
        "hybrid_cache": ("混合缓存", "Hybrid cache"), "hybrid_multi": ("混合多盘", "Mixed-media disks"),
        "multi_disk": ("多盘", "Multiple disks"), "single": ("单盘", "Single disk"),
        "shared_fs": ("共享文件系统", "Shared filesystem"),
    }
    layout = layout_labels.get(topo.get("storage_layout"), ("", ""))[0 if zh else 1]
    disks = _rows(topo.get("disks"))
    unmounted = _rows(topo.get("unmounted_disks"))
    count = f"{len(disks)} {'个设备' if zh else 'disks'}" if disks else ""
    unmounted_count = f"{len(unmounted)} {'个未挂载' if zh else 'unmounted'}" if unmounted else ""
    storage = " · ".join(filter(None, (media, layout, count, unmounted_count)))
    environment = " · ".join(filter(None, (
        ("非 Root / 共享主机" if zh else "Non-Root / Box") if topo.get("non_root") else "",
        topo.get("network_mode"), ("缓冲 I/O" if zh else "Buffered I/O") if plan.get("buffered_mode") else "",
    )))
    devices = [f"{disk.get('name') or disk.get('dev') or '—'} ({disk.get('media') or '—'})"
               for disk in disks[:5]]
    if len(disks) > 5:
        devices.append(f"+{len(disks) - 5}")
    return storage, environment, " · ".join(devices)


def _sequential(point, plan):
    if isinstance(point.get("is_seq"), bool):
        return point["is_seq"]
    stage = str(point.get("stage") or "").lower()
    if "随机" in stage or "mix" in stage or "rand" in stage:
        return False
    if "顺序" in stage or "seq" in stage:
        return True
    minute, seconds = _num(point.get("min")), _num(plan.get("sustained_seq_sec"))
    return minute is None or seconds is None or minute <= max(1, seconds // 60)


def _color_bw(mb):
    return C_GRN if mb >= 200 else (C_YEL if mb >= 20 else C_RED)


def _fio_rows(value):
    return [r for r in _rows(value) if r.get("name") and not r.get("error")]


_FIO_LABELS = {
    "RND8K_70_30": "Rand 8 KiB 70/30", "RND16K_70_30": "Rand 16 KiB 70/30",
    "SEQ128K_50_50": "Seq 128 KiB 50/50", "BUF1M_50_50": "Buf 1 MiB 50/50",
    "OLTP_8K_Q32": "OLTP 8 KiB Q32", "WEB_16K_Q8": "Web 16 KiB Q8",
    "WAL_4K_FSYNC1": "WAL 4 KiB fsync/1", "CONG_4K_FSYNC4": "Rand 4 KiB fsync/4",
    "PT_SEED_16K_32T": "PT Seed 16 KiB", "PT_HASH_256K_16T": "PT Hash 256 KiB",
    "BACKUP_64K_16T": "Backup 64 KiB", "BURST_4K_32T": "Burst 4 KiB",
}


def _fio_label(name, include_direction=True):
    name = str(name)
    match = re.fullmatch(r"(SEQ1M|RND4K)_([RW])_(Q\d+)", name)
    if match:
        pattern, direction, depth = match.groups()
        block = "Seq 1 MiB" if pattern == "SEQ1M" else "Rand 4 KiB"
        operation = (" Read" if direction == "R" else " Write") if include_direction else ""
        return f"{block}{operation} {depth}"
    return _FIO_LABELS.get(name, name)


def _runtime_line(data, zh):
    eta = _mapping(data.get("eta_accuracy"))
    estimated = _num(eta.get("estimated_min", _mapping(data.get("plan")).get("est_total_min")))
    actual = _num(eta.get("actual_min", data.get("elapsed_min")))
    if estimated is not None and actual is not None:
        label = "预计 / 实际" if zh else "Estimated vs Actual"
        unit = "分钟" if zh else "min"
        return f"{label} · {estimated:.2f} / {actual:.2f} {unit}"
    if actual is not None:
        return f"实际耗时 · {actual:.2f} 分钟" if zh else f"Elapsed · {actual:.2f} min"
    return ""


def _phase_summary_line(data, zh):
    timings = _mapping(data.get("phase_timings"))
    if not timings:
        return ""
    def seconds(phase):
        return _num(timings.get(phase)) or 0
    labels = ("磁盘", "网络/IP", "CPU") if zh else ("Disk", "Net/IP", "CPU")
    disk = sum(seconds(phase) for phase in ("ioping", *FIO_JOB_COUNTS, "sustained_a", "sustained_b", "meta"))
    groups = zip(labels, (disk, max(seconds("network"), seconds("ip_quality")), seconds("geekbench")))
    return " · ".join(f"{label} {duration:.1f}s" for label, duration in groups if duration > 0)


# The CLI is distributed as a single file. Share its public schema with the server.
_JOB_FIELDS = "name r_bw_mbs r_iops r_p95_ms r_p99_ms w_bw_mbs w_iops w_p95_ms w_p99_ms w_bytes error"
_REPORT_FIELDS = {
    "root": ("version lang report_time elapsed_min phase_timings eta_accuracy selected plan topology geekbench "
             "overselling disk_score lifetime ioping matrix production concurrency sustained network ip_quality metadata sample_preview"),
    "phase_timings": "topo ioping matrix prod concurrency sustained_a sustained_b network ip_quality meta geekbench cleanup",
    "eta_accuracy": "estimated_min actual_min delta_pct",
    "selected": "ioping matrix prod concurrency sustained network ip_quality meta",
    "plan": ("disk_total_gb disk_used_gb disk_avail_gb target_ratio_pct stress_file_gb stress_file_clamped "
             "matrix_file_gb disk_used_pct high_usage_warning budget_total_min matrix_item_sec sustained_seq_sec "
             "sustained_mix_sec stress_effective_gb probe_write_mbs probe_read_mbs ioengine direct buffered_mode est_total_min phase_b_size_gb"),
    "topology": ("disks mounted_data_disks unmounted_disks hybrid_detected multi_disk_detected storage_layout "
                 "effective_media has_ipv4 has_ipv6 nat_detected network_mode non_root virtualized masked_ip virt "
                 "profile arch os loadavg cpu_model cpu_cores cpu_mhz mem swap mount_dev base_dev has_block_dev "
                 "iostat_dev fs_type disk_model rotational scheduler read_ahead_kb write_cache sector trim_supported"),
    "disks": "name dev size_gb media fstype model mounted",
    "geekbench": "version single_core multi_core url",
    "overselling": "score tier media d_bw d_4k d_lat d_drop",
    "disk_score": "score grade s_seq s_4k s_lat s_conc s_sust s_meta",
    "lifetime": "smart_available smart_power_on_hours smart_raw_status fs_created mount_count lifetime_writes",
    "ioping": "direct_seek_direct direct_seek cached_read sync_write",
    **dict.fromkeys(("matrix", "production", "concurrency", "seq_write", "rand_mixed"), _JOB_FIELDS),
    "sustained": "seq_write rand_mixed timeline summary",
    "timeline": "min is_seq sample_seconds r_s r_mb w_s w_mb w_await util",
    "summary": "initial_w_mb steady_w_mb retention_pct slc_drop_detected",
    "network": "hubs downloads",
    "hubs": "hub loss min avg max",
    "downloads": "name mbs mbps",
    "ip_quality": ("has_ipv4 has_ipv6 nat_detected network_mode meta ip_family type_consensus probes denied_count "
                   "restricted_count total_probes denial_pct risk port25_open composite_risk composite_tier "
                   "risk_sources dnsbl_hits dnsbl_total dnsbl_checked dnsbl_skipped"),
    "meta": "asn org location hosting native_type ping0_geo",
    "probes": "service state detail ok code region region_source",
    "risk_sources": "api raw score",
    "metadata": "files create_fps stat_fps read_fps delete_fps",
}
_REPORT_LISTS = {"matrix": 32, "production": 32, "concurrency": 32, "disks": 16,
                 "mounted_data_disks": 16, "unmounted_disks": 16, "timeline": 512,
                 "hubs": 40, "downloads": 8, "probes": 14, "risk_sources": 20,
                 "dnsbl_hits": 32, "dnsbl_skipped": 32}
_V4 = r"(?:\d{1,3}\.){3}\d{1,3}"
_IP_LITERAL = re.compile(
    rf"(?:[\da-fA-F]{{0,4}}:){{2,8}}(?:{_V4}|[\da-fA-F]{{0,4}})(?:%[\w.-]+)?|{_V4}"
)
_PRIVATE = re.compile(
    r"(?i)private key|ssh-(?:rsa|ed25519)|traceback|(?:host(?:name)?|user(?:name)?|password|token|secret|env)\s*[:=]"
    r"|proxy\s*[:=]\s*(?:\w+://|\S+:\d+)|\b[A-Z_][A-Z_0-9]*=\S|/(?:home|users|root)/|://\S+@"
)


def mask_address(value):
    text = str(value)
    if re.fullmatch(r"(?:\d{1,3}\.){2}\*\.\*|(?:[\da-fA-F]{1,4}:){2}\*:\*", text):
        return text
    try:
        addr = ipaddress.ip_address(text.split("%")[0])
    except ValueError:
        return "Unknown"
    if addr.version == 4:
        return ".".join(addr.exploded.split(".")[:2]) + ".*.*"
    return ":".join(addr.exploded.split(":")[:2]) + ":*:*"


def public_text(text):
    if _PRIVATE.search(text):
        return "[redacted]"

    def redact(match):
        value = match[0]
        if text.startswith("*:*", match.end()) and value.count(":") == 2 and value.endswith(":"):
            return value
        if re.fullmatch(r"\d{1,2}:\d{2}:\d{2}", value):
            return value  # clock time
        return mask_address(value)

    return _IP_LITERAL.sub(redact, text)


def public_report(data):
    def record(obj, section):
        if not isinstance(obj, dict):
            raise ValueError("Invalid report object")
        out = {}
        for key in _REPORT_FIELDS[section].split():
            if key not in obj:
                continue
            value = obj[key]
            if value is None:
                out[key] = None
                continue
            if section not in ("phase_timings", "selected") and key in _REPORT_LISTS:
                if not isinstance(value, list) or len(value) > _REPORT_LISTS[key]:
                    raise ValueError("Invalid report list")
                if key.startswith("dnsbl_"):
                    if not all(isinstance(item, str) for item in value):
                        raise ValueError("Invalid DNSBL")
                    value = [public_text(item[:80]) for item in value]
                else:
                    value = [record(item, "disks" if key.endswith("disks") else key) for item in value]
            elif section not in ("phase_timings", "selected") and key in _REPORT_FIELDS:
                value = record(value, key)
            elif isinstance(value, str):
                if len(value) > 512:
                    raise ValueError("Long report field")
                value = public_text(_xml_text(value))
                if section == "disks" and key == "name" and not re.fullmatch(r"[a-zA-Z0-9._-]+", value):
                    value = "virtual"
                if key == "url" and not re.fullmatch(r"https://browser\.geekbench\.com/v[56]/cpu/\d+", value):
                    continue
                if key in ("mount_dev", "base_dev", "dev") and not re.fullmatch(r"/dev/[\w.-]+|overlay|virtual", value):
                    value = "virtual"
            elif key in ("ip_family", "location", "native_type", "hosting", "network_mode", "profile",
                         "media", "type_consensus", "virt", "arch", "lang", "region", "service", "state"):
                raise ValueError("Invalid text field")
            elif not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > 1e24:
                raise ValueError("Invalid report scalar")
            out[key] = value
        return out

    result = record(data, "root")
    if not isinstance(result.get("topology"), dict):
        raise ValueError("Missing topology")
    result["topology"]["masked_ip"] = mask_address(data["topology"].get("masked_ip"))
    ipq = result.get("ip_quality") or {}
    probes = ipq.get("probes") or []
    if probes:
        names = set()
        for probe in probes:
            name = probe.get("service")
            if not isinstance(name, str) or not name or name in names or len(name) > 40:
                raise ValueError("Invalid service")
            names.add(name)
            if (probe["state"] not in ("pass", "restricted", "denied") if "state" in probe
                    else not isinstance(probe.get("ok"), bool)):
                raise ValueError("Invalid probe state")
        ipq.update(unlock_score(probes), total_probes=len(probes))
        ipq["denial_pct"] = round(100 - ipq["unlock_pct"], 1)
        ipq["risk"] = "low" if ipq["denial_pct"] < 15 else "mid" if ipq["denial_pct"] <= 40 else "high"
    return result


def _platform_state(probe):
    state = probe.get("state")
    if state not in ("pass", "restricted", "denied"):
        ok = probe.get("ok")
        state = "pass" if ok is True else "denied" if ok is False else "unknown"
    return state


def _platform_display(probe):
    state = _platform_state(probe)
    mark = {"pass": "✔", "restricted": "◐", "denied": "✘", "unknown": "—"}[state]
    label = f"{mark} {_shown(probe.get('service'))}"
    if probe.get("region"):
        label += f" [{probe['region']}]"
    if state in ("restricted", "denied"):
        detail = probe.get("detail")
        if not detail and probe.get("code") is not None:
            detail = f"HTTP {probe['code']}"
        if detail:
            label += f" ({detail})"
    return state, label


def _retention_line(sus, zh):
    summary = _mapping(sus.get("summary"))
    retention = _num(summary.get("retention_pct"))
    if retention is None:
        return ""
    label = "稳态写入保留率" if zh else "Steady-State Retention"
    line = f"{label} · {retention:.1f}%"
    if summary.get("slc_drop_detected"):
        line += " · SLC 缓存速降" if zh else " · SLC drop detected"
    return line


def build_sections(data, lang=None, site_url=None):
    """Build shared ANSI sections for the CLI and terminal SVG exports."""
    lang = _report_lang(data, lang)
    L = I18N[lang]
    s_url = site_url or data.get("site_url") or DEFAULT_SITE_URL
    skip = f"{C_BRED}{L['skip_txt']}{C_RST}"
    t, p = _mapping(data.get("topology")), _mapping(data.get("plan"))
    max_cols, label_w = 80, 22
    continuation = " " * label_w

    def value_lines(value, color=C_GRN, prefix="", width=max_cols):
        wrapped = _wrap_vis(f"{color}{value}{C_RST}", width - label_w)
        return (prefix or continuation) + ("\n" + continuation).join(wrapped)

    def kv(key, value, color=C_GRN, width=max_cols, ver=None):
        label = L[key].format(ver=ver).rstrip()
        if ver is not None and _vis_width(label) >= label_w:
            label, value = L["k_gb_skip"], f"{ver} · {value}"
        prefix = f"{C_CYN}{_pad_vis(label, label_w)}{C_RST}"
        return value_lines(value, color, prefix, width)

    def fields(template, values, **keys):
        return L[template].format(**{name: _shown(values.get(key)) for name, key in keys.items()})

    def centered(value):
        return [" " * ((max_cols - _vis_width(line)) // 2) + line for line in _wrap_vis(value, max_cols)]

    def bandwidth(bw, iops):
        if not (bw or iops):
            return "—"
        count = _fmt(iops, 0)
        full = f"{_fmt(bw, 1, 'MB/s')} ({count})"
        if len(full) <= 20:
            return full
        compact = f"{_fmt(bw, 1, 'M')} ({count})"
        if len(compact) <= 20:
            return compact
        return f"{_fmt_cell(bw, 9, 1, 'M')} ({_fmt_cell(iops, 8, 0)})"

    def disk_table(rows):
        lines = [f"{C_CYN}{_pad_vis(L['th_item'], 18)} {_pad_vis(L['th_r'], 20)} {_pad_vis(L['th_w'], 20)} {'p95':>9} {'p99':>9}{C_RST}"]
        for row in rows:
            r, w = (_num(row.get(k)) for k in ("r_iops", "w_iops"))
            bw_r, bw_w = (_num(row.get(k)) for k in ("r_bw_mbs", "w_bw_mbs"))
            tails = []
            for percentile in ("p95", "p99"):
                vals = [_num(row.get(f"{direction}_{percentile}_ms")) for direction in ("r", "w")]
                tails.append(_pad_vis(_tail_ms(max((v for v in vals if v is not None), default=None)), 9, "right"))
            col = _color_bw(max(bw_r or 0, bw_w or 0))
            name = _fio_label(row["name"])
            if _vis_width(name) > 18 and re.fullmatch(r"(SEQ1M|RND4K)_[RW]_Q\d+", str(row["name"])):
                name = name.replace(" Read ", " R ").replace(" Write ", " W ")
            names = _wrap_vis(name, 18)
            lines.append(f"{C_CYN}{_pad_vis(names[0], 18)}{C_RST} {col}{_pad_vis(bandwidth(bw_r, r), 20)} "
                         f"{_pad_vis(bandwidth(bw_w, w), 20)}{C_RST} {' '.join(tails)}")
            lines.extend(f"{C_CYN}{part}{C_RST}" for part in names[1:])
        return lines

    algorithm = L["algo_line"].format(gb=_shown(p.get("stress_file_gb")), mins=_shown(p.get("budget_total_min")))
    runtime = _runtime_line(data, lang == "zh")
    phase_summary = _phase_summary_line(data, lang == "zh")
    zh = lang == "zh"
    storage, environment, devices = _storage_summary(t, p, zh)
    sec_overview = [
        "+" * max_cols,
        *centered(f"{C_B}{L['title']}: {C_CYN}{_shown(t.get('masked_ip'))}{C_RST}"),
        *centered(f"{C_U}https://github.com/arimrs/DiskQuality{C_RST}"),
        *centered(f"bash <(curl -sL {s_url})"),
        *centered(L["time_ver"].format(t=_shown(data.get("report_time")), v=_shown(data.get("version")))),
        *centered(algorithm),
        *(centered(runtime) if runtime else []),
        *(centered(phase_summary) if phase_summary else []),
        "+" * max_cols, L["s1"], f"{C_YEL}{L['grp_hw']}{C_RST}",
        kv("k_virt", f"{_shown(t.get('virt'))} · {str(t.get('profile') or 'vps').upper()} ({_shown(t.get('arch'))})"),
        kv("k_os", _shown(t.get("os"))),
        kv("k_cpu", f" {_shown(t.get('cpu_model'))} ", C_INV),
        value_lines(f" ╚═ {fields('cpu_sub', t, cores='cpu_cores', mhz='cpu_mhz', load='loadavg')} ", C_INV),
        kv("k_mem", f" {fields('mem_val', t, mem='mem', swap='swap')} ", C_INV),
        kv("k_disk", f" {fields('disk_val', {**p, **t}, model='disk_model', tot='disk_total_gb', used='disk_used_gb', avail='disk_avail_gb')} ", C_INV),
        kv("k_dev", fields("dev_val", t, dev="mount_dev", fs="fs_type", rota="rotational", sched="scheduler")),
        kv("k_cache", fields("cache_val", {**t, "trim": L["trim_yes"] if t.get("trim_supported") else L["trim_no"] if "trim_supported" in t else "—"}, wc="write_cache", ra="read_ahead_kb", sec="sector", trim="trim")),
        kv("k_spec", fields("spec_val", {"ioengine": "libaio", "direct": 1, **p}, sgb="stress_file_gb", mgb="matrix_file_gb", ioe="ioengine", dir="direct"), C_YEL),
        *([kv("k_layout", storage)] if storage else []),
        *([value_lines(devices, C_RST)] if devices and (t.get("multi_disk_detected") or t.get("hybrid_detected")) else []),
        *([kv("k_env", environment)] if environment else []),
        "", f"{C_YEL}{L['grp_eval']}{C_RST}",
    ]
    d_sc = _mapping(_module(data, "disk_score"))
    ds = _num(d_sc.get("score"))
    if ds is not None:
        ds_col = C_BG_GRN if ds >= 70 else C_BG_YEL if ds >= 45 else C_BG_RED
        sec_overview.append(
            kv("k_dscore", f" {ds:.1f} / 100 · {_shown(d_sc.get('grade'))} {C_RST} {C_GRN}{_mini_bar(ds)}", ds_col)
        )
        for d_idx, d_line in enumerate(fields("ds_sub", d_sc, **{k: k for k in _RADAR_KEYS}).split("\n")):
            prefix = "╚═ " if d_idx == 0 else "   "
            sec_overview.append(value_lines(prefix + d_line))
    os_idx = _mapping(_module(data, "overselling"))
    score = _num(os_idx.get("score"))
    if score is not None:
        tier = _shown(os_idx.get("tier"))
        col = {"t0": C_BG_GRN, "t1": C_BG_GRN, "t2": C_BG_YEL, "t3": C_BG_RED}.get(tier, C_BG_YEL)
        sub = fields("os_sub", os_idx, media="media", d_bw="d_bw", d_4k="d_4k", d_lat="d_lat", d_drop="d_drop")
        sec_overview.append(
            kv("k_oscore", f" {score:.1f} / 100 · {L.get(f'os_{tier}', tier)} {C_RST} {C_YEL}{_mini_bar(score)}", col)
        )
        for s_idx, s_line in enumerate(sub.split("\n")):
            prefix = "╚═ " if s_idx == 0 else "   "
            sec_overview.append(value_lines(prefix + s_line))
    gb = _mapping(_module(data, "geekbench"))
    if gb:
        scores = "  ".join(f"{C_BG_GRN} {L[lbl]}: {_shown(gb.get(key))} {C_RST}" for lbl, key in (("gb_sc", "single_core"), ("gb_mc", "multi_core")))
        sec_overview.append(kv("k_gb", scores, ver=gb.get("version") or "Geekbench"))
        if gb.get("url"):
            sec_overview.append(kv("k_gb_url", f"{C_U}{gb['url']}"))
        if gb.get("note"):
            sec_overview.append(value_lines(gb["note"], C_YEL))
    else:
        sec_overview.append(kv("k_gb_skip", skip))
    sec_overview += ["", L["s2"]]
    io = _mapping(_module(data, "ioping"))
    if io:
        for lbl, key in (("k_seek", "direct_seek"), ("k_cread", "cached_read"), ("k_swrite", "sync_write")):
            value = _shown(io.get(key))
            if key == "direct_seek" and io.get("direct_seek_direct") is False:
                value += " · " + ("缓冲 I/O" if zh else "Buffered I/O")
            sec_overview.append(kv(lbl, value))
    else:
        sec_overview.append(kv("k_res", skip))

    sec_disk = [L["s3"]]
    matrix = _fio_rows(_module(data, "matrix"))
    seq_rows = [r for r in matrix if str(r["name"]).startswith(("SEQ", "BUF"))]
    rnd_rows = [r for r in matrix if str(r["name"]).startswith("RND")]
    for grp, rows in (("grp_seq", seq_rows), ("grp_rnd", rnd_rows)):
        if rows:
            sec_disk += [f"{C_YEL}{L[grp]}{C_RST}"] + disk_table(rows)
    if not seq_rows and not rnd_rows:
        sec_disk.append(kv("k_res", skip))
    for heading, rows in (("s4", _fio_rows(_module(data, "production", "prod"))),
                          ("s5", _fio_rows(_module(data, "concurrency")))):
        sec_disk += ["", L[heading]] + (disk_table(rows) if rows else [kv("k_res", skip)])

    sec_endurance = [L["s6"].format(gb=_shown(p.get("stress_file_gb")))]
    sus = _mapping(_module(data, "sustained"))
    sw, ms = _mapping(sus.get("seq_write")), _mapping(sus.get("rand_mixed"))
    if sw and not sw.get("error"):
        written = _num(sw.get("w_bytes"))
        sec_endurance.append(kv("k_seq", L["seq_val"].format(
            gb=_fmt(written / 1024**3 if written is not None else None, 2),
            bw=_shown(sw.get("w_bw_mbs")), p99=_shown(sw.get("w_p99_ms")))))
    if ms and not ms.get("error"):
        riops = _fmt(ms.get("r_iops"), 0)
        wiops = _fmt(ms.get("w_iops"), 0)
        sec_endurance.append(kv("k_mix", L["mix_val"].format(
            rbw=_fmt(ms.get("r_bw_mbs"), 1), riops=riops,
            wbw=_fmt(ms.get("w_bw_mbs"), 1), wiops=wiops,
            p99=_fmt(ms.get("w_p99_ms"), 2)), C_YEL))
    retention = _retention_line(sus, lang == "zh")
    if retention:
        color = C_YEL if _mapping(sus.get("summary")).get("slc_drop_detected") else C_GRN
        sec_endurance.append(f"{color}{retention}{C_RST}")
    timeline = _rows(sus.get("timeline"))
    if timeline:
        write_rates = (_num(pt.get("w_mb")) for pt in timeline)
        values = [v for v in write_rates if v is not None]
        if values:
            scale = max(map(abs, values)) or 1
            avg = scale * (math.fsum(v / scale for v in values) / len(values))
            desc = "写入 最低 / 平均 / 峰值" if lang == "zh" else "Write min / avg / peak"
            sec_endurance.append(f"{C_CYN}{desc}  {C_GRN}{_sparkline(values)}{C_RST}  {min(values):.2f} / {avg:.2f} / {max(values):.2f} MB/s")
        columns = (("min", L["th_min"], 6, 0, ""), ("stage", L["th_stg"], 15, 0, ""),
                   ("r_mb", L["th_rmb"], 8, 2, ""), ("w_mb", L["th_wmb"], 8, 2, ""),
                   ("r_s", "r/s", 8, 1, ""), ("w_s", "w/s", 8, 1, ""),
                   ("w_await", "w_await", 9, 2, "ms"), ("util", "%util", 7, 1, "%"))
        sec_endurance.append(C_CYN + " ".join(_pad_vis(h, w, "left" if k in ("min", "stage") else "right")
                                             for k, h, w, _, _ in columns) + C_RST)
        for pt in timeline:
            stage = L["stg_seq"] if _sequential(pt, p) else L["stg_mix"]
            minute = _num(pt.get("min"))
            min_label = L["min_fmt"].format(m=int(minute)).rstrip() if minute is not None else "—"
            if _vis_width(min_label) > 6:
                min_label = _fmt_cell(minute, 6, 0)
            cells = [_pad_vis(min_label, 6), _pad_vis(stage, 15)]
            for k, _, width, digits, unit in columns[2:]:
                value = _num(pt.get(k))
                if k in ("r_s", "w_s") and abs(value or 0) >= 10000:
                    digits = 0
                cell = _tail_ms(value, width) if k == "w_await" else _fmt_cell(value, width, digits, unit)
                cells.append(_pad_vis(cell, width, "right"))
            col = C_GRN if (_num(pt.get("w_mb")) or 0) >= 50 else C_YEL
            sec_endurance.append(f"{' '.join(cells[:2])} {col}{' '.join(cells[2:4])}{C_RST} {' '.join(cells[4:])}")
    if len(sec_endurance) == 1:
        sec_endurance.append(kv("k_res", skip))

    sec_netip = [L["s7"]]
    net = _mapping(_module(data, "network"))
    hubs = _rows(net.get("hubs"))
    if hubs:
        sec_netip.append(f"{C_CYN}{_pad_vis(L['th_node'], 26)} {_pad_vis(L['th_rtt'], 28)} {_pad_vis(L['th_loss'], 7, 'right')}{C_RST}")
        for h in hubs:
            name = _shown(h.get("hub"))
            reg = _hub_region(name)
            h_lbl = f"[{L[reg]}] {name}" if reg else name
            avg = _num(h.get("avg"))
            rtt = " / ".join(_fmt(h.get(k)) for k in ("min", "avg", "max")) + " ms" if avg is not None and avg >= 0 else ("超时" if lang == "zh" else "Timeout") if avg is not None else "—"
            col = C_GRN if avg is not None and 0 <= avg < 120 else C_YEL if avg is not None and avg >= 0 else C_RED
            loss = _pad_vis(_fmt_cell(h.get("loss"), 7, 0, "%"), 7, "right")
            for i, (hub_line, rtt_line) in enumerate(itertools.zip_longest(
                    _wrap_vis(h_lbl, 26), _wrap_vis(rtt, 28), fillvalue="")):
                line = f"{C_CYN}{_pad_vis(hub_line, 26)}{C_RST} {col}{_pad_vis(rtt_line, 28)}{C_RST}"
                sec_netip.append(f"{line} {loss}" if i == 0 else line)
    dl = _rows(net.get("downloads"))
    if dl:
        for i, d in enumerate(dl):
            line = f"{_shown(d.get('name'))}: {_shown(d.get('mbs'))} MB/s ({_shown(d.get('mbps'))} Mbps)"
            sec_netip.append(kv("k_dl", line) if i == 0 else value_lines(line))
    if not hubs and not dl:
        sec_netip.append(kv("k_res", skip))

    sec_netip += ["", L["s8"]]
    ipq = _mapping(_module(data, "ip_quality"))
    if ipq:
        im = _mapping(ipq.get("meta"))
        risk_colors = {"low": C_BG_GRN, "mid": C_BG_YEL, "high": C_BG_RED}
        tier, risk = _shown(ipq.get("composite_tier")), _shown(ipq.get("risk"))
        port25, bl_hits = ipq.get("port25_open"), ipq.get("dnsbl_hits")
        bl_tot = ipq.get("dnsbl_total", 3)
        checked = ipq.get("dnsbl_checked")
        bl_count = checked if isinstance(checked, int) else bl_tot
        dns_notes = ipq.get("dnsbl_skipped") or []
        p25 = (f"{C_BG_GRN} ✔ {L['p25_ok']} " if port25 is True else
               f"{C_BG_RED} ✘ {L['p25_no']} " if port25 is False else "—") + C_RST
        dnsbl = "—"
        if isinstance(bl_hits, list) and bl_count:
            dnsbl = (f"{C_BG_RED} ✘ {len(bl_hits)}/{bl_count} ({','.join(map(str, bl_hits))}) " if bl_hits else
                     f"{C_BG_GRN} ✔ 0/{bl_count} {'无命中' if lang == 'zh' else 'Clean'} ") + C_RST
        if isinstance(checked, int):
            dnsbl += f" · {checked}/{bl_tot} " + ("已查" if lang == "zh" else "checked")
        if dns_notes:
            dnsbl += (" · 跳过 " if lang == "zh" else " · Skipped ") + ", ".join(map(str, dns_notes))
        identity = " · ".join(str(ipq[k]) for k in ("ip_family", "type_consensus") if ipq.get(k))
        sec_netip += [
            f"{C_YEL}{L['grp_ip_base']}{C_RST}",
            kv("k_asn", f"{_shown(im.get('asn'))} ({_shown(im.get('org'))}) · {_shown(im.get('location'))}"),
            kv("k_ipattr", identity or f"{_shown(im.get('native_type'))} · ip-api: {_shown(im.get('hosting'))}", C_YEL),
            kv("k_ping0", _shown(im.get("ping0_geo"))),
            kv("k_p25", p25), kv("k_dnsbl", dnsbl),
            "", f"{C_YEL}{L['grp_ip_risk']}{C_RST}",
        ]
        comp = _num(ipq.get("composite_risk"))
        if comp is not None:
            sec_netip.append(kv("k_risk", f" {comp:.1f} / 100 · {L.get(f'risk_{tier}', tier)} {C_RST} {C_YEL}{_mini_bar(comp)}", risk_colors.get(tier, C_BG_YEL)))
        srcs = [f"{_shown(x.get('api'))}: {_shown(x.get('raw'))}" for x in _rows(ipq.get("risk_sources"))]
        if srcs:
            sec_netip.append(kv("k_risk_src", " | ".join(srcs)))
        tally = f"{_shown(ipq.get('denied_count'))}/{_shown(ipq.get('total_probes'))}"
        if isinstance(ipq.get("restricted_count"), int):
            tally += f" · ◐ {ipq['restricted_count']}"
        sec_netip += ["", f"{C_YEL}{L['grp_ip_plat']}{C_RST}",
                      kv("k_deny", f" {_fmt(ipq.get('denial_pct'), 1, '%')} ({tally}) {L.get(f'risk_{risk}', risk)} ", risk_colors.get(risk, C_BG_YEL))]
        records = _rows(ipq.get("probes"))
        if records:
            score = unlock_score(records)["unlock_score_display"]
            sec_netip.append(("  解锁评分: " if zh else "  Unlock score: ") + C_CYN + score + C_RST)
        probes = []
        colors = {"pass": C_GRN, "restricted": C_YEL, "denied": C_RED, "unknown": C_RST}
        for pr in _rows(ipq.get("probes")):
            state, display = _platform_display(pr)
            probes.append([f"{colors[state]}{part}{C_RST}" for part in _wrap_vis(display, 36)])
        for i in range(0, len(probes), 2):
            left, right = probes[i], probes[i + 1] if i + 1 < len(probes) else []
            for a, b in itertools.zip_longest(left, right, fillvalue=""):
                sec_netip.append(f"  {_pad_vis(a, 36)}  {b}" if b else f"  {a}")
    else:
        sec_netip.append(kv("k_res", skip))

    sec_meta = [L["s9"]]
    m = _mapping(_module(data, "metadata", "meta"))
    life = _mapping(_module(data, "lifetime", "meta"))
    if m:
        sec_meta.append(kv("k_meta", fields("meta_val", m, c="create_fps", s="stat_fps", r="read_fps", d="delete_fps"), width=76))
    if life:
        poh = life.get("smart_power_on_hours")
        hours = L["smart_poh"].format(h=poh) if poh is not None else ""
        sec_meta += [kv("k_smart", f"{_shown(life.get('smart_raw_status'))}{hours}", C_YEL, width=76),
                     kv("k_ext4", fields("ext4_val", life, cr="fs_created", mc="mount_count", lw="lifetime_writes"), width=76)]
    if not m and not life:
        sec_meta.append(kv("k_res", skip))

    footer = ["=" * max_cols]
    if ipq:
        footer.append("IPQuality · https://github.com/xykt/IPQuality")
    if data.get("report_url"):
        footer.append(kv("k_url", f"{C_U}{data['report_url']}"))
    sections = {}
    for key, part in zip(REPORT_PAGES[1:], (sec_overview, sec_disk, sec_endurance, sec_netip, sec_meta)):
        width = 76 if key == "meta" else max_cols
        sections[key] = "\n".join(line for entry in part for line in _wrap_vis(entry, width))
    full = "\n\n".join(sections.values()) + "\n" + "\n".join(footer)
    return {"full": full, **sections}


def render_p2_ansi(data, lang=None, site_url=None):
    return build_sections(data, lang=lang, site_url=site_url)["full"]


SVG_MONO = '"Hack Nerd Font", "Hack Nerd Font Mono", "Hack", "Noto Sans Mono CJK SC", monospace'
ANSI_COLOR_MAP = {
    "30": "#c0ccda", "31": "#ff8291", "32": "#65eba4", "33": "#ffd166",
    "34": "#85bcff", "35": "#c4a7ff", "36": "#69deff", "37": "#f8fafc",
}
ANSI_BG_MAP = {
    "41": "#ff8291", "42": "#65eba4", "43": "#ffd166", "46": "#69deff", "47": "#253144",
}


def _xml_text(value):
    return _XML_INVALID.sub("", strip_ansi(str(value)))


def _svg_escape(value):
    return html.escape(_xml_text(value))


def parse_ansi_spans(line):
    default = "#f1f5f9"
    fg, bg, bold, ul = default, None, False, False
    spans = []
    for i, token in enumerate(_SGR.split(line)):
        if i % 2:
            for code in token[2:-1].split(";"):
                if code in ("", "0"):
                    fg, bg, bold, ul = default, None, False, False
                elif code in ANSI_COLOR_MAP:
                    fg = ANSI_COLOR_MAP[code]
                elif code in ANSI_BG_MAP:
                    bg = ANSI_BG_MAP[code]
                elif code == "1":
                    bold = True
                elif code == "4":
                    ul = True
                elif code == "22":
                    bold = False
                elif code == "24":
                    ul = False
                elif code == "39":
                    fg = default
                elif code == "49":
                    bg = None
        elif token:
            clean = _xml_text(token)
            if clean:
                spans.append((clean, fg, bg, bold, ul))
    return spans


def render_ansi_to_svg_str(ansi_text, title=None):
    """Render 24px terminal text on a canvas sized tightly to its visual columns."""
    lines = str(ansi_text).split("\n")
    cell, line_height, pad_x, first_y = 14.5, 40, 22, 76
    parsed = []
    for line in lines:
        spans = []
        column = 0
        for txt, fg, bg, bold, ul in parse_ansi_spans(line):
            expanded = []
            for ch in txt:
                if ch == "\t":
                    count = 8 - column % 8
                    expanded.append(" " * count)
                    column += count
                else:
                    expanded.append(ch)
                    column += _char_width(ch)
            spans.append(("".join(expanded), fg, bg, bold, ul))
        parsed.append((spans, column))

    content_cols = max(80, max((n for _, n in parsed), default=0))
    width = math.ceil(content_cols * cell + pad_x * 2 + 8)
    height = first_y + (len(lines) - 1) * line_height + 32
    badge = "DiskQuality · Objective Telemetry"
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="terminal-title">',
        f'<title id="terminal-title">{_svg_escape(title or badge)}</title>',
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="7" fill="#10141a" stroke="#415067"/>',
        f'<line x1="1" x2="{width - 1}" y1="44.5" y2="44.5" stroke="#415067"/>',
        f'<g font-family="{_svg_escape(SVG_MONO)}" font-size="24" xml:space="preserve" style="white-space:pre">',
        '<rect x="22" y="16" width="4" height="14" fill="#65eba4"/>',
        f'<text x="38" y="28" fill="#c6d3e2" font-size="15" font-weight="700">{_svg_escape(badge)}</text>',
    ]
    for idx, (spans, _) in enumerate(parsed):
        y = first_y + idx * line_height
        label = "".join(t for t, *_ in spans).strip()
        if re.fullmatch(r"\+{4,}|={4,}", label):
            svg.append(f'<line x1="{pad_x}" x2="{width - pad_x}" y1="{y - 7.5}" y2="{y - 7.5}" stroke="#415067"/>')
            continue
        heading = re.match(r"(?:[一二三四五六七八九]、|[1-9]\. )", label)
        cur_x = pad_x
        for txt, fg, bg, bold, ul in spans:
            px_w = _vis_width(txt) * cell
            if bg:
                svg.append(f'<rect x="{cur_x - 1:.1f}" y="{y - 24}" width="{px_w + 2:.1f}" height="32" rx="3" fill="{bg}"/>')
                fg, bold = ("#f8fafc" if bg == ANSI_BG_MAP["47"] else "#10141a"), True
            elif heading:
                fg, bold = "#f8fafc", True
            # Place padded columns explicitly for SVG engines that use their own
            # font metrics for textLength or trim leading and trailing whitespace.
            text_x = cur_x
            for part in re.split(r"( {2,})", txt):
                visible = part.strip(" ")
                lead = len(part) - len(part.lstrip(" "))
                text_w = _vis_width(visible) * cell
                if visible:
                    weight = ' font-weight="700"' if bold else ''
                    decoration = ' text-decoration="underline"' if ul else ''
                    svg.append(f'<text x="{text_x + lead * cell:.1f}" y="{y}" textLength="{text_w:.1f}" lengthAdjust="spacingAndGlyphs" fill="{fg}"{weight}{decoration}>{_svg_escape(visible)}</text>')
                text_x += _vis_width(part) * cell
            cur_x += px_w
    svg.append("</g></svg>")
    return "\n".join(svg)


def render_nodeseek_md(data, lang=None, site_url=None):
    """Render the NodeSeek image tabs with the visual summary first."""
    L = I18N[_report_lang(data, lang)]
    s_url = str(site_url or data.get("site_url") or DEFAULT_SITE_URL).rstrip("/")
    r_url = str(data.get("report_url") or s_url).rstrip("/")
    tabs = [L["card_tab"], *L["tabs"]]
    keys = ("card", *REPORT_PAGES)
    blocks = [f"::: tab-item {label}\n![{label}]({r_url}/{key}.svg)\n:::" for label, key in zip(tabs, keys)]
    return f"{L['res_link']}：[{r_url}]({r_url})\n\n:::: tabs\n" + "\n\n".join(blocks) + "\n::::\n"


def render_standard_md(data, lang=None, site_url=None):
    """Render the visual summary and a collapsible full terminal report."""
    lang = _report_lang(data, lang)
    L = I18N[lang]
    s_url = str(site_url or data.get("site_url") or DEFAULT_SITE_URL).rstrip("/")
    r_url = str(data.get("report_url") or s_url).rstrip("/")
    summary = "完整终端报告" if lang == "zh" else "Full Terminal Report"
    return (
        f"{L['res_link']}：[{r_url}]({r_url})\n\n"
        f"![DiskQuality Visual Card]({r_url}/card.svg)\n\n"
        f"<details>\n<summary>{summary}</summary>\n\n"
        f"![DiskQuality Full Report]({r_url}/full.svg)\n\n</details>\n"
    )


_CARD_INK = "#f8fafc"
_CARD_MUTED = "#c0ccda"
_CARD_LINE = "#3b495d"
_CARD_GREEN, _CARD_CYAN = "#65eba4", "#69deff"
_CARD_AMBER, _CARD_ROSE, _CARD_VIOLET = "#ffd166", "#ff8291", "#c4a7ff"
_REGION_COLORS = {"reg_ap": _CARD_CYAN, "reg_us": _CARD_VIOLET, "reg_eu": _CARD_GREEN}
_HUB_REGIONS = {"JP": "reg_ap", "SG": "reg_ap", "HK": "reg_ap", "US": "reg_us",
                "DE": "reg_eu", "UK": "reg_eu", "NL": "reg_eu"}


def _hub_region(name):
    match = re.search(r"\(([A-Z]{2})\)", name)
    return _HUB_REGIONS.get(match[1]) if match else None


def _fit_svg_text(value, width, size):
    """Fit a conservative local-font budget, allowing for CJK and wide fallback glyphs."""
    value = " ".join(_xml_text(_shown(value)).split())
    # Hack advances 0.602 em. Reserve a full em for CJK and fallback symbols.
    widths = [size * (1.02 if ord(ch) > 127 else 0.61) for ch in value]
    if sum(widths) <= width:
        return value
    used = size
    for i, advance in enumerate(widths):
        used += advance
        if used > width:
            return value[:i].rstrip() + "…"
    return value


class _VisualSVG:
    def __init__(self):
        self.parts = []

    def rect(self, x, y, w, h, fill, radius=0, stroke="none"):
        self.parts.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius:g}" fill="{fill}" stroke="{stroke}"/>')

    def line(self, x1, y1, x2, y2, color=_CARD_LINE, width=1):
        self.parts.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{color}" stroke-width="{width:g}" stroke-linecap="round"/>')

    def circle(self, x, y, r, fill):
        self.parts.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}"/>')

    def text(self, x, y, value, width, size=18, color=_CARD_MUTED, weight=500, anchor="start"):
        value = _fit_svg_text(value, width, size)
        self.parts.append(f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(value)}</text>')

    def panel(self, x, y, w, h):
        self.rect(x + .5, y + .5, w - 1, h - 1, "#141922", 6, _CARD_LINE)

    def pill(self, x, y, w, value, color=_CARD_CYAN, size=17.5, height=32):
        self.rect(x, y, w, height, "#1c2633", 3, _CARD_LINE)
        self.text(x + w / 2, y + height / 2 + size * .34, value, w - 12, size, color, 700, "middle")

    def bar(self, x, y, w, fraction, color=_CARD_GREEN, height=6):
        self.rect(x, y, w, height, "#3b495d", 2)
        if fraction is not None and fraction > 0:
            self.rect(x, y, w * min(fraction, 1), height, color, 2)

    def ring(self, x, y, score, color):
        radius = 37
        length = 2 * math.pi * radius
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="none" stroke="#3b495d" stroke-width="7"/>')
        if score is not None and score > 0:
            offset = length * (1 - min(score, 100) / 100)
            self.parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="none" stroke="{color}" stroke-width="7" stroke-linecap="round" stroke-dasharray="{length:.4f} {length:.4f}" stroke-dashoffset="{offset:.4f}" transform="rotate(-90 {x} {y})"/>')
        label = "N/A" if score is None else _fmt(score)
        size = 19 if len(label) > 4 else 23
        self.text(x, y + size * .36, label, 60, size, _CARD_INK, 760, "middle")


def _scale_fraction(value, maximum):
    return min(value, maximum) / maximum if value is not None and value > 0 and maximum > 0 else 0


def _runs(points):
    run = []
    for point in points:
        if point is not None:
            run.append(point)
        elif run:
            yield run
            run = []
    if run:
        yield run


def _card_radar(svg, x, y, disk, zh):
    labels = ("顺序", "4K", "延迟", "并发", "持久", "元数据") if zh else ("Seq", "4K", "Lat", "Conc", "Sust", "Meta")
    vals = [_num(disk.get(k)) for k in _RADAR_KEYS]
    cx, cy, radius = x + 228, y + 228, 104

    def point(i, ratio):
        angle = math.pi * (i / 3 - 0.5)
        return cx + math.cos(angle) * radius * ratio, cy + math.sin(angle) * radius * ratio

    def coords(points):
        return " ".join(f"{px:.1f},{py:.1f}" for px, py in points)

    for ratio in (.25, .50, .75, 1):
        svg.parts.append(f'<polygon points="{coords(point(i, ratio) for i in range(6))}" fill="none" stroke="{_CARD_LINE}"/>')
    for i, label in enumerate(labels):
        px, py = point(i, 1)
        svg.line(cx, cy, px, py)
        lx, ly = point(i, 1.38 if i in (0, 3) else 1.10)
        anchor = "middle" if i in (0, 3) else "start" if i < 3 else "end"
        svg.text(lx, ly + 6, f"{label} {_shown(disk.get(_RADAR_KEYS[i]))}", 118, 18, _CARD_INK, 700, anchor)
    vertices = [point(i, _scale_fraction(value, 100)) if value is not None else None for i, value in enumerate(vals)]
    if all(p is not None for p in vertices):
        svg.parts.append(f'<polygon points="{coords(vertices)}" fill="none" stroke="#45dacc" stroke-width="2.4"/>')
    else:
        for a, b in zip(vertices, vertices[1:] + vertices[:1]):
            if a is not None and b is not None:
                svg.line(*a, *b, "#45dacc", 2.4)
    for vertex in vertices:
        if vertex is not None:
            svg.circle(*vertex, 4.2, "#6ee7b7")

    # Keep the scale legible over the radar spokes and outline.
    for ratio in (.25, .50, .75, 1):
        tick_y = cy - radius * ratio + 15
        svg.rect(cx - 21, tick_y - 9, 42, 18, "#141922", 3)
        svg.text(cx, tick_y + 5, f"{ratio:.0%}", 42, 15, "#b8c5d6", anchor="middle")


def _card_endurance(svg, x, y, sus, plan, zh):
    seq = _mapping(sus.get("seq_write"))
    if seq.get("error"):
        seq = {}
    written = _num(seq.get("w_bytes"))
    badges = (
        (("已写入 " if zh else "Written ") + _fmt(written / 1024**3 if written is not None else None, 1, " GB"), _CARD_GREEN),
        (("均速 " if zh else "Avg ") + _fmt(seq.get("w_bw_mbs"), 1, " MB/s"), _CARD_CYAN),
        ("p99 " + _fmt(seq.get("w_p99_ms"), 1, " ms"), _CARD_AMBER),
    )
    for i, (label, color) in enumerate(badges):
        svg.pill(x + 20 + i * 216, y + 54, 208, label, color, 17.5, 32)

    retention = _retention_line(sus, zh)
    if retention:
        color = _CARD_AMBER if _mapping(sus.get("summary")).get("slc_drop_detected") else _CARD_GREEN
        svg.text(x + 660, y + 111, retention, 310, 17 if zh else 16, color, 700, "end")

    points = _rows(sus.get("timeline"))
    series = [[_num(p.get(key)) for p in points] for key in ("w_mb", "w_await")]
    if not any(v is not None for values in series for v in values):
        svg.text(x + 20, y + 135, "无逐分钟采样" if zh else "No per-minute samples", 580, 19)
        return
    left, top, w, h = x + 78, y + 174, 524, 188
    bottom = top + h
    scales = [max(1, max((v for v in values if v is not None), default=0)) for values in series]
    slot = w / len(points)
    phase = [_sequential(pt, plan) for pt in points]
    for i, is_seq in enumerate(phase):
        svg.rect(left + slot * i, top, slot + .1, h, "#152b2c" if is_seq else "#22273e")
    svg.text(left, top - 14, "wMB/s", 84, 17.5, _CARD_GREEN, 680)
    svg.text(left + w, top - 14, "w_await · ms", 146, 17.5, _CARD_AMBER, 680, anchor="end")
    phases = (("A · 顺序写入" if zh else "A · Seq write", _CARD_GREEN),
              ("B · 随机混合" if zh else "B · Rand mix", _CARD_VIOLET))
    for i, (label, color) in enumerate(phases):
        lx = x + 20 + i * 162
        svg.circle(lx + 5, y + 106, 4, color)
        svg.text(lx + 18, y + 111, label, 144, 17, color, 700)
    svg.line(x + 20, y + 130, x + 660, y + 130)
    for i in range(5):
        gy = bottom - h * i / 4
        svg.line(left, gy, left + w, gy)
        svg.text(left - 8, gy + 5, _fmt(scales[0] * (i / 4)), 66, 16.5, anchor="end")
        svg.text(left + w + 8, gy + 5, _fmt(scales[1] * (i / 4)), 66, 16.5)

    for idx, values in enumerate(series):
        color = (_CARD_GREEN, _CARD_AMBER)[idx]
        plot = [(left + slot * (i + .5), bottom - h * _scale_fraction(v, scales[idx]))
                if v is not None else None for i, v in enumerate(values)]
        for run in _runs(plot):
            if idx == 0 and len(run) > 1:
                x0, y0 = run[0]
                path = [f"M{x0:.2f},{y0:.2f}"]
                for (xa, ya), (xb, yb) in zip(run, run[1:]):
                    mid = (xa + xb) / 2
                    path.append(f"C{mid:.2f},{ya:.2f} {mid:.2f},{yb:.2f} {xb:.2f},{yb:.2f}")
                curve = " ".join(path)
                svg.parts.append(f'<path d="{curve} V{bottom} H{x0:.2f} Z" fill="#194137"/>')
                svg.parts.append(f'<path d="{curve}" fill="none" stroke="{color}" stroke-width="2.4"/>')
            elif len(run) == 1:
                svg.circle(*run[0], 3.5, color)
            else:
                coords = " ".join(f"{px:.2f},{py:.2f}" for px, py in run)
                svg.parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.4" stroke-dasharray="6 5"/>')
    tick_ids = {round(i * (len(points) - 1) / 6) for i in range(7)}
    for i in sorted(tick_ids):
        minute = _num(points[i].get("min"))
        if minute is not None:
            svg.text(left + slot * (i + .5), bottom + 24, _fmt(minute, 0) + (" 分" if zh else "m"),
                     56, 17.5, anchor="middle")


def _card_workloads(svg, x, y, rows, zh):
    svg.text(x + 38, y, "负载 / 方向" if zh else "WORKLOAD / DIR", 190, 17.5, _CARD_MUTED, 700)
    svg.text(x + 286, y, "MB/s", 68, 17.5, _CARD_MUTED, 700)
    svg.text(x + 402, y, "IOPS", 60, 17.5, _CARD_MUTED, 700)
    svg.text(x + 488, y, "p99 ms", 86, 17.5, _CARD_MUTED, 700)
    maximum = max((bw for _, _, bw, _, _ in rows if bw is not None), default=1)
    for i, (label, direction, bw, iops, tail) in enumerate(rows):
        cy = y + 35 + i * 35
        color = _CARD_CYAN if direction == "R" else _CARD_GREEN
        if i % 2 == 0:
            svg.rect(x + 12, cy - 22, 565, 33, "#172131", 6)
        svg.text(x + 20, cy, direction, 16, 18, color, 750)
        svg.text(x + 38, cy, label, 180, 18, _CARD_INK, 680)
        svg.bar(x + 220, cy - 8, 58, _scale_fraction(bw, maximum), color, 6)
        svg.text(x + 286, cy, _fmt(bw, 1), 98, 18.5, _CARD_INK, 650)
        svg.text(x + 402, cy, _fmt(iops, 0), 84, 18.5, _CARD_INK, 620)
        svg.text(x + 488, cy, _fmt(tail, 2), 90, 18.5, _CARD_AMBER, 650)


def _preview_workloads(data):
    matrix = {str(r["name"]): r for r in _fio_rows(_module(data, "matrix"))}
    conc = {str(r["name"]): r for r in _fio_rows(_module(data, "concurrency"))}
    jobs = [(matrix, f"{name}_{direction}_{depth}", (direction,))
            for name, depths in (("SEQ1M", ("Q32", "Q1")), ("RND4K", ("Q1", "Q64")))
            for depth in depths for direction in ("R", "W")]
    jobs.extend((conc, name, directions) for name, directions in (
        ("PT_SEED_16K_32T", ("R",)), ("BACKUP_64K_16T", ("R", "W"))))
    rows = []
    for source, key, directions in jobs:
        row = source.get(key, {})
        for direction in directions:
            prefix = direction.lower()
            values = tuple(_num(row.get(f"{prefix}_{metric}")) for metric in ("bw_mbs", "iops", "p99_ms"))
            if any(v is not None and v > 0 for v in values):
                rows.append((_fio_label(key, include_direction=False), direction, *values))
    return rows


def _card_connectivity(svg, x, y, hubs, downloads, ipq, zh, hub_step):
    if hubs:
        maximum = max(1, max((_num(h.get("max")) or 0 for h in hubs), default=0))
        for i, hub in enumerate(hubs):
            cy = y + i * hub_step
            label = _shown(hub.get("hub"))
            color = _REGION_COLORS.get(_hub_region(label), _CARD_MUTED)
            svg.circle(x + 20, cy - 5, 3.8, color)
            svg.text(x + 32, cy, label, 178, 18, _CARD_INK, 650)
            a, mid, b = (_num(hub.get(key)) for key in ("min", "avg", "max"))
            start, length = x + 216, 73
            svg.line(start, cy - 5, start + length, cy - 5, "#293951", 3.5)
            if mid is not None and mid >= 0:
                if a is not None and b is not None and a >= 0 and b >= 0:
                    svg.line(start + length * _scale_fraction(a, maximum), cy - 5,
                             start + length * _scale_fraction(b, maximum), cy - 5, color, 4.5)
                svg.circle(start + length * _scale_fraction(mid, maximum), cy - 5, 4.5, color)
                value = " / ".join(_fmt(v) for v in (a, mid, b))
            else:
                value = ("超时" if zh else "Timeout") if mid is not None else "—"
            svg.text(x + 300, cy, value, 234, 18, _CARD_INK)
        y += len(hubs) * hub_step + 14
    if downloads:
        svg.text(x + 20, y, "大文件下行" if zh else "BULK DOWNLOAD", 180, 17.5, _CARD_MUTED, 700)
        for i, dl in enumerate(downloads):
            dl_name = str(dl.get("name") or "").replace("Cloudflare ", "CF ").replace("CacheFly 100MB", "CacheFly")
            svg.pill(x + 20 + i * 259, y + 12, 249,
                     f"{dl_name} · {_fmt(dl.get('mbs'), 1, ' MB/s')}", _CARD_CYAN, 17, 34)
        y += 78
    probes = {str(p.get("service")): p for p in _rows(ipq.get("probes"))}
    if probes:
        svg.text(x + 20, y, "平台可达性" if zh else "PLATFORM REACHABILITY", 260, 17.5, _CARD_MUTED, 700)
        colors = {"pass": "#6ee7a1", "restricted": _CARD_AMBER, "denied": "#fb7185", "unknown": _CARD_MUTED}
        score = unlock_score(list(probes.values()))["unlock_score_display"]
        svg.text(x + 290, y, ("解锁评分: " if zh else "Unlock: ") + score, 238, 18, _CARD_CYAN, 700)
        for i, probe in enumerate(probes.values()):
            state, label = _platform_display(probe)
            label = label.split(" (")[0]
            svg.pill(x + 18 + (i % 2) * 258, y + 12 + (i // 2) * 42, 248, label, colors[state], 17.5, 34)
    if not hubs and not downloads and not probes:
        svg.text(x + 20, y, "未测 / 未包含" if zh else "Skipped / Not Included", 482, 19)


def render_visual_card_svg(data, lang=None, site_url=None):
    """Render a standalone 1200-pixel telemetry infographic with large, readable typography."""
    lang = _report_lang(data, lang)
    zh = lang == "zh"
    L = I18N[lang]
    t, plan = _mapping(data.get("topology")), _mapping(data.get("plan"))
    disk, over, gb, ipq, sus, net = (_mapping(_module(data, key)) for key in
                                     ("disk_score", "overselling", "geekbench", "ip_quality", "sustained", "network"))
    meta, life = (_mapping(_module(data, key, "meta")) for key in ("metadata", "lifetime"))
    hubs = _rows(net.get("hubs"))[:8]
    downloads = _rows(net.get("downloads"))[:2]
    rows = _preview_workloads(data)
    has_radar = any(_num(disk.get(k)) is not None for k in _RADAR_KEYS)
    hero_h = 196
    kpi_y = 24 + hero_h + 16
    kpi_h = 204
    storage, environment, devices = _storage_summary(t, plan, zh)
    if not (t.get("multi_disk_detected") or t.get("hybrid_detected")):
        devices = ""
    storage_y = kpi_y + kpi_h + 16
    storage_h = 92 if devices else 64 if storage or environment else 0
    analytics_y = storage_y + (storage_h + 16 if storage_h else 0)
    analytics_h = 414 if has_radar or _rows(sus.get("timeline")) else 160 if sus else 120
    perf_y = analytics_y + analytics_h + 16
    meta_h = (224 if meta else 140) if life else (148 if meta else 0)
    meta_stack = meta_h + 16 if meta_h else 0
    fio_h = max(112, 90 + 35 * len(rows))
    net_h = (110 + 35 * len(hubs) + (14 if hubs else 0) + (78 if downloads else 0)
             + (42 * ((len(_rows(ipq.get("probes"))) + 1) // 2) + 10))
    perf_h = max(fio_h + meta_stack, net_h)
    hub_step = 35 + min(6, (perf_h - net_h) / max(1, len(hubs)))
    meta_y = perf_y + perf_h - meta_h
    foot_y = perf_y + perf_h + 16
    height = foot_y + (94 if data.get("report_url") else 66) + (28 if ipq else 0)
    svg = _VisualSVG()
    svg.parts.extend([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-labelledby="card-title">',
        f'<title id="card-title">DiskQuality · {_svg_escape(L["card_tab"])}</title>',
        f'<g font-family="{_svg_escape(SVG_MONO)}">',
    ])
    svg.rect(.5, .5, 1199, height - 1, "#10141a", 8, _CARD_LINE)
    svg.rect(24.5, 24.5, 1151, hero_h - 1, "#141922", 6, _CARD_LINE)
    svg.rect(44, 41, 34, 5, _CARD_GREEN)
    identity = ("客观存储遥测" if zh else "OBJECTIVE STORAGE TELEMETRY")
    if data.get("sample_preview") is True:
        identity += " · " + ("示例数据" if zh else "SAMPLE DATA")
    svg.text(88, 49, identity, 494, 18.5, "#92e7da", 750)
    svg.text(42, 100, "DiskQuality", 505, 34, _CARD_INK, 790)
    svg.pill(44, 121, 206, data.get("version") or VERSION, _CARD_GREEN, 16.5, 32)
    svg.pill(258, 121, 122, t.get("masked_ip"), _CARD_CYAN, 16.5, 32)
    plat_parts = [str(t[k]).replace(" (VDS)", "") for k in ("profile", "virt", "arch") if t.get(k)]
    platform = " / ".join(dict.fromkeys(plat_parts))
    svg.pill(388, 121, 196, platform or "—", _CARD_VIOLET, 16.5, 32)
    svg.line(600, 44, 600, 200, "#33475c")
    svg.text(616, 58, "CPU", 56, 17.5, "#92e7da", 740)
    svg.text(670, 58, t.get("cpu_model"), 388, 18, _CARD_INK, 680)
    cores = _shown(t.get("cpu_cores"))
    core_unit = "核" if zh else "core" if _num(cores) == 1 else "cores"
    svg.text(1154, 58, f"{cores} {core_unit}", 90, 18, _CARD_CYAN, 680, anchor="end")
    svg.text(616, 88, "磁盘" if zh else "DISK", 56, 17.5, "#92e7da", 740)
    svg.text(670, 88, t.get("disk_model"), 482, 19, _CARD_INK, 680)
    total, used, avail = (_num(plan.get(f"disk_{key}_gb")) for key in ("total", "used", "avail"))
    cap_labels = ("已用", "可用", "总容量") if zh else ("Used", "Avail", "Total")
    for i, (label, value) in enumerate(zip(cap_labels, (used, avail, total))):
        svg.text(616 + i * 180, 124, f"{label} {_fmt(value, 1, ' GB')}", 176, 18, _CARD_INK, 620)
    fractions = [_scale_fraction(v, total or 0) for v in (used, avail)]
    svg.bar(616, 135, 536, 0, _CARD_CYAN, 8)
    if fractions[0]:
        svg.rect(616, 135, 536 * fractions[0], 8, _CARD_GREEN, 4)
    free_fraction = min(fractions[1], 1 - fractions[0])
    if free_fraction > 0:
        svg.rect(616 + 536 * fractions[0], 135, 536 * free_fraction, 8, _CARD_CYAN, 4)
    svg.text(616, 174, data.get("report_time"), 536, 18)
    runtime = _runtime_line(data, zh)
    if runtime:
        svg.text(616, 200, runtime, 536, 18, _CARD_CYAN, 650)
    phase_summary = _phase_summary_line(data, zh)
    if phase_summary:
        svg.text(44, 190, phase_summary, 540, 17.5)

    labels = ("硬盘综合评分", "超售指数 ↓", "CPU Geekbench", "IP 综合风控 ↓") if zh else (
        "Disk Quality Score", "Overselling Index ↓", "CPU Geekbench", "IP Composite Risk ↓")
    for i, label in enumerate(labels):
        x = 24 + i * 292
        svg.panel(x, kpi_y, 276, kpi_h)
        color = (_CARD_GREEN, _CARD_AMBER, _CARD_VIOLET, _CARD_CYAN)[i]
        svg.rect(x + 18, kpi_y + 20, 4, 18, color, 2)
        svg.text(x + 30, kpi_y + 35, label, 234, 20 if zh else 19, _CARD_INK, 760)
    ring_y = kpi_y + 112
    ds = _num(disk.get("score"))
    svg.ring(94, ring_y, ds, _CARD_GREEN)
    svg.text(144, ring_y - 7, "/ 100", 110, 20, _CARD_MUTED, 650)
    if ds is not None and disk.get("grade"):
        svg.pill(142, ring_y + 9, 138, f"{'等级' if zh else 'Grade'} {disk['grade']}", _CARD_GREEN, 18, 34)
    score = _num(over.get("score"))
    tier = _shown(over.get("tier"))
    short_tiers = {"t0": "Near-Dedicated", "t1": "Light Sharing",
                   "t2": "Moderate Oversell", "t3": "Heavy Oversell"}
    tier_label = L.get(f"os_{tier}", tier) if zh else short_tiers.get(tier, tier)
    over_color = _CARD_ROSE if score is not None and score > 60 else _CARD_AMBER if score is not None and score > 35 else _CARD_GREEN
    svg.ring(386, ring_y, score, over_color)
    svg.text(436, ring_y - 7, tier_label if score is not None else "/ 100", 148, 18, _CARD_INK, 700)
    if over.get("media"):
        svg.pill(434, ring_y + 9, 144, f"{'基准' if zh else 'Ref'} · {_shown(over['media'])}", over_color, 17.5, 34)
    gb_scores = [_num(gb.get(k)) for k in ("single_core", "multi_core")]
    skipped = "未测 / 未包含" if zh else "Skipped / Not Included"
    if any(value is not None for value in gb_scores):
        svg.pill(628, kpi_y + 54, 236, gb.get("version") or "Geekbench", _CARD_VIOLET, 17.5, 32)
        for i, (label, value, color) in enumerate(zip((L["gb_sc"], L["gb_mc"]), gb_scores, (_CARD_CYAN, _CARD_VIOLET))):
            y = ring_y + 1 + i * 48
            svg.text(628, y, label, 135, 19, _CARD_INK, 700)
            svg.text(864, y, _fmt(value, 0), 100, 20, _CARD_INK, 750, "end")
            svg.bar(628, y + 9, 236, _scale_fraction(value, max(1, *(v or 0 for v in gb_scores))), color, 6)
    else:
        svg.text(628, ring_y + 4, gb.get("note") or skipped, 236, 18)
    risk = _num(ipq.get("composite_risk"))
    risk_color = _CARD_ROSE if risk is not None and risk > 55 else _CARD_AMBER if risk is not None and risk > 25 else _CARD_GREEN
    if ipq:
        svg.ring(970, ring_y, risk, risk_color)
        ip_meta = _mapping(ipq.get("meta"))
        native = str(ip_meta.get("native_type") or "")
        for label, local in (("机房/Datacenter", "机房" if zh else "DC"),
                             ("住宅/Residential", "住宅" if zh else "Residential"),
                             ("原生/Native", "原生" if zh else "Native"),
                             ("广播/Broadcast", "广播" if zh else "Broadcast")):
            native = native.replace(label, local)
        hosting = str(ip_meta.get("hosting") or "")
        if hosting.lower() in ("datacenter", "hosting"):
            hosting = "机房" if zh else "DC"
        type_short = {"datacenter": "机房" if zh else "DC", "residential": "住宅" if zh else "Res",
                      "mixed": "混合" if zh else "Mixed"}.get(str(ipq.get("type_consensus") or ""), "")
        identity = " · ".join(part for part in (ipq.get("ip_family"), type_short) if part)
        if not identity:
            identity = " · ".join(part for part in (native, hosting if hosting not in native else "") if part)
        if identity:
            svg.text(1090, ring_y - 39, identity, 144, 17, _CARD_VIOLET, 680, "middle")
        tier = ipq.get("composite_tier")
        svg.text(1090, ring_y - 7, L.get(f"risk_{tier}", tier), 144, 18, _CARD_INK, 680, "middle")
        port = ipq.get("port25_open")
        port_label = L["p25_ok"] if port is True else ("未开放" if zh else "Blocked") if port is False else "—"
        svg.pill(1016, ring_y + 9, 148, f"P25 · {port_label}",
                 _CARD_ROSE if port is False else _CARD_GREEN if port is True else _CARD_MUTED, 16, 34)
        hits = ipq.get("dnsbl_hits")
        checked = ipq.get("dnsbl_checked")
        total_zones = ipq.get("dnsbl_total", 3)
        hit_count = checked if isinstance(checked, int) else total_zones
        dns = f"{len(hits)}/{hit_count}" if isinstance(hits, list) and hit_count else "—"
        svg.text(918, kpi_y + 184, f"DNSBL {dns}", 100, 16, _CARD_ROSE if hits else _CARD_MUTED, 700)
        if ipq.get("dnsbl_skipped"):
            note = ", ".join(map(str, ipq["dnsbl_skipped"])).replace(" (Open DNS)", "")
            svg.text(1160, kpi_y + 184, ("跳过 " if zh else "Skip ") + note, 144, 16, anchor="end")
        elif isinstance(checked, int):
            coverage = f"{checked}/{total_zones} " + ("已查" if zh else "checked")
            svg.text(1160, kpi_y + 184, coverage, 144, 16, anchor="end")
    else:
        svg.text(920, ring_y + 4, skipped, 236, 18)

    if storage_h:
        svg.panel(24, storage_y, 1152, storage_h)
        svg.text(44, storage_y + 38, "存储布局" if zh else "Storage", 130, 19, _CARD_INK, 740)
        svg.text(178, storage_y + 38, storage, 570, 19, _CARD_VIOLET if t.get("hybrid_detected") else _CARD_CYAN, 680)
        if environment:
            svg.text(1154, storage_y + 38, environment, 396, 19, _CARD_AMBER if plan.get("buffered_mode") else _CARD_MUTED, 620, anchor="end")
        if devices:
            svg.text(178, storage_y + 68, devices, 972, 17.5)

    svg.panel(24, analytics_y, 456, analytics_h)
    svg.text(44, analytics_y + 36, "六维硬盘雷达" if zh else "6-Axis Disk Radar", 382, 20, _CARD_INK, 760)
    if has_radar:
        _card_radar(svg, 24, analytics_y, disk, zh)
    else:
        svg.text(44, analytics_y + 80, skipped, 382, 19)
    svg.panel(496, analytics_y, 680, analytics_h)
    svg.text(516, analytics_y + 36, "50% 容量持久曲线" if zh else "50% Capacity Endurance", 656, 20, _CARD_INK, 760)
    if sus:
        _card_endurance(svg, 496, analytics_y, sus, plan, zh)
    else:
        svg.text(516, analytics_y + 80, skipped, 656, 19)

    svg.panel(24, perf_y, 589, perf_h - meta_stack)
    svg.text(44, perf_y + 36, "FIO 矩阵与 PT / 备份" if zh else "FIO Matrix & PT / Backup", 544, 20, _CARD_INK, 760)
    if rows:
        _card_workloads(svg, 24, perf_y + 66, rows, zh)
    else:
        svg.text(44, perf_y + 78, skipped, 544, 19)
    svg.panel(629, perf_y, 547, perf_h)
    svg.text(649, perf_y + 36, "全球延迟与平台可达性" if zh else "Global RTT & Platform Access", 504, 20, _CARD_INK, 760)
    if hubs:
        svg.text(649, perf_y + 66, "TCP RTT · ms", 130, 16.5, _CARD_MUTED, 680)
        for i, (key, color) in enumerate(_REGION_COLORS.items()):
            svg.text(785 + 54 * i, perf_y + 66, L[key], 48, 16.5, color, 700)
        svg.text(1152, perf_y + 66, "min / avg / max", 158, 16.5, _CARD_MUTED, 650, anchor="end")
    _card_connectivity(svg, 629, perf_y + 98, hubs, downloads, ipq, zh, hub_step)

    if meta_h:
        svg.panel(24, meta_y, 589, meta_h)
        svg.text(44, meta_y + 34, "元数据与介质寿命" if zh else "Metadata & Media Lifetime", 549, 20, _CARD_INK, 760)
        if meta:
            metrics = ("创建", "Stat", "读取", "删除") if zh else ("Create", "Stat", "Read", "Unlink")
            for i, (label, key) in enumerate(zip(metrics, ("create_fps", "stat_fps", "read_fps", "delete_fps"))):
                svg.pill(44 + (i % 2) * 280, meta_y + 48 + (i // 2) * 42, 269, f"{label} · {_fmt(meta.get(key), 0, ' f/s')}", _CARD_GREEN, 18, 34)
        if life:
            ly = meta_y + (156 if meta else 66)
            hours = life.get("smart_power_on_hours")
            smart = f"SMART · {_shown(life.get('smart_raw_status'))}"
            if hours is not None:
                smart += f" · {_shown(hours)} h"
            ext = L["ext4_val"].format(cr=_shown(life.get("fs_created")), mc=_shown(life.get("mount_count")),
                                       lw=_shown(life.get("lifetime_writes")))
            created, counters = ext.split(" | ", 1)
            svg.text(44, ly, smart, 549, 17.5, _CARD_INK)
            svg.text(44, ly + 26, f"Ext4 · {created}", 549, 17.5)
            svg.text(44, ly + 52, counters, 549, 17.5)
    svg.line(25, foot_y, 1175, foot_y)
    svg.text(32, foot_y + 34, "github.com/arimrs/DiskQuality", 360, 19, _CARD_CYAN, 700)
    s_url = site_url or data.get("site_url") or DEFAULT_SITE_URL
    svg.text(1168, foot_y + 34, f"bash <(curl -sL {s_url})", 740, 19, _CARD_INK, 650, "end")
    if data.get("report_url"):
        svg.text(32, foot_y + 66, data["report_url"], 1135, 18.5, _CARD_MUTED)
    if ipq:
        svg.text(32, height - 23, "IPQuality · https://github.com/xykt/IPQuality", 1120, 17, _CARD_MUTED)
    svg.parts.append("</g></svg>")
    return "\n".join(svg.parts)


def thorough_cleanup(work_dir, target_dir="/", do_trim=False):
    """Thoroughly terminate any lingering workers, remove all temporary files/dirs, and optionally TRIM."""
    _kill_all_active_procs()
    for _ in range(3):
        if not os.path.exists(work_dir):
            break
        shutil.rmtree(work_dir, ignore_errors=True)
        if os.path.exists(work_dir):
            time.sleep(0.2)
    try:
        if do_trim and _is_root() and shutil.which("fstrim"):
            subprocess.run(["fstrim", target_dir], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        pass


def _file_size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def _measure_probe_speed(work_dir):
    path = os.path.join(work_dir, ".py_probe.bin")
    mib = 1024**2
    written = 64
    try:
        with mmap.mmap(-1, mib) as block:
            block[:] = os.urandom(mib)
            for direct in (True, False):
                try:
                    with _io_file(path, os.O_CREAT | os.O_TRUNC | os.O_RDWR, direct) as fd:
                        started = time.perf_counter()
                        for offset in range(0, written * mib, mib):
                            block[:8] = offset.to_bytes(8, "little")
                            _write_at(fd, block, offset)
                        os.fdatasync(fd) if hasattr(os, "fdatasync") else os.fsync(fd)
                        write_mbs = written / max(time.perf_counter() - started, 0.001)
                        if not direct and hasattr(os, "posix_fadvise"):
                            try:
                                os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
                            except OSError:
                                pass
                        started = time.perf_counter()
                        for offset in range(0, written * mib, mib):
                            _read_at(fd, block, offset, direct)
                        read_mbs = written / max(time.perf_counter() - started, 0.001)
                    return round(write_mbs, 1), round(read_mbs, 1)
                except OSError:
                    continue
        return 150.0, 150.0
    finally:
        Path(path).unlink(missing_ok=True)


def _work_dir(target, pid):
    import pwd
    uid = os.getuid()
    try:
        user = pwd.getpwuid(uid).pw_name
    except KeyError:
        user = str(uid)
    user_safe = re.sub(r"[^a-zA-Z0-9_-]", "_", user)
    return os.path.join(target, f".diskquality_work_{user_safe}_{pid}")


def _launcher_work_dir(target, pid):
    work_dir = _work_dir(target, pid)
    if pid != os.getppid():
        raise ValueError("Benchmark workspace PID does not match launcher")
    stat = os.lstat(work_dir)
    if os.path.islink(work_dir) or not os.path.isdir(work_dir) or stat.st_uid != os.getuid() or stat.st_mode & 0o077:
        raise ValueError(f"Unsafe benchmark workspace: {work_dir}")
    return work_dir


def _warn_disk_usage(plan, lang):
    if plan["high_usage_warning"]:
        message = (f"[Disk space] {plan['disk_used_pct']:.1f}% used. Endurance file capped at "
                   f"{plan['stress_file_gb']} GiB." if lang == "en" else
                   f"[磁盘空间] 已用 {plan['disk_used_pct']:.1f}%，持久压测文件上限 {plan['stress_file_gb']} GiB。")
        print(f"{C_YEL}{message}{C_RST}", file=sys.stderr, flush=True)


def run_benchmark_cli(args):
    lang = args.lang.lower() if args.lang.lower() in ("zh", "en") else "zh"
    L = I18N[lang]
    work_pid = getattr(args, "work_pid", None)
    work_dir = _work_dir(args.target, work_pid or os.getpid())
    _space_limits(args.target, not _is_root())
    if work_pid:
        work_dir = _launcher_work_dir(args.target, work_pid)
    else:
        os.mkdir(work_dir, mode=0o700)
    t_start = time.perf_counter()
    tz = timezone(timedelta(hours=8))
    start_str = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S (Taipei Time)")

    cleaned_flag = {"done": False}

    def _emergency_cleanup(from_signal=False):
        if cleaned_flag["done"]:
            return
        cleaned_flag["done"] = True
        thorough_cleanup(work_dir, args.target)
        if from_signal:
            if lang == "en":
                print(f"\n{C_YEL}[Abort Cleanup] Interrupted — terminated all benchmark workers & thoroughly removed {work_dir} (´• ω •`){C_RST}", flush=True)
            else:
                print(f"\n{C_YEL}[中断清理] 检测到临时退出，已终止全部压测进程并彻底清理 {work_dir} 与积累文件 (´• ω •`){C_RST}", flush=True)

    atexit.register(_emergency_cleanup, False)
    for sig in (signal.SIGINT, signal.SIGTERM, getattr(signal, "SIGHUP", signal.SIGTERM)):
        try:
            signal.signal(sig, lambda s, f: (_emergency_cleanup(True), os._exit(130)))
        except Exception:
            pass

    sel = {k: getattr(args, k).lower() == "y" for k in ("ioping", "matrix", "prod", "concurrency", "sustained", "network", "ip_quality", "meta")}
    gb_mode = (getattr(args, "geekbench", "gb6") or "skip").lower()
    if gb_mode not in ("gb5", "gb6"):
        gb_mode = "skip"

    # 3. Time-weighted visual progress bar with live speed-calibrated ETA (kaomoji only at 100% end)
    end_kaomojis = (
        "(ﾉ◕ヮ◕)ﾉ*:･ﾟ✧", "( •̀ ω •́ )✧", "(๑•̀ㅂ•́)و✧", "ヾ(•ω•`)o",
        "(o´ω`o)ﾉ", "٩(｡•́‿•̀｡)۶", "(*^▽^*)", "(☆▽☆)",
        "ヽ(✿ﾟ▽ﾟ)ノ", "(｡･ω･｡)ﾉ♡", "(*≧ω≦)", "(づ￣ 3￣)づ",
        "٩(ˊᗜˋ*)و", "✧*｡٩(ˊᗜˋ*)و✧*｡", "(￣▽￣)ノ", "o(*￣▽￣*)ブ",
        "(≧▽≦)/", "ヾ(≧▽≦*)o", "(●'◡'●)", "ヽ(•̀ω•́ )ゝ",
    )

    with ThreadPoolExecutor(max_workers=2) as pool:
        public_ips = tuple(pool.map(_detect_public_ip, ("-4", "-6")))
    public_ip = public_ips[0] or public_ips[1]
    network_env = detect_network_environment(public_ip, None, public_ips=public_ips)
    topo = collect_system_topology(args.target, forced_profile=args.profile, public_ip=public_ip, network_env=network_env)
    ioe, io_direct = probe_fio_capabilities(work_dir) if any(
        sel[k] for k in (*FIO_JOB_COUNTS, "sustained")) else ("libaio", 1)
    prof = topo["profile"]
    probe_w = args.probe_write_mbs
    probe_r = args.probe_read_mbs
    if not math.isfinite(probe_w) or probe_w <= 0.0:
        probe_w, probe_r = _measure_probe_speed(work_dir)
    plan = calc_adaptive_plan(args.target, args.minutes, probe_w, profile=prof,
                              probe_read_mbs=probe_r if math.isfinite(probe_r) and probe_r > 0 else None)
    if not work_pid:
        _warn_disk_usage(plan, lang)
        if topo["non_root"]:
            print("Non-Root / Box Mode" if lang == "en" else "非 Root / 共享主机模式（Non-Root / Box）", flush=True)
    plan.update(ioengine=ioe, direct=io_direct, buffered_mode=io_direct == 0)
    rt, msz = plan["matrix_item_sec"], plan["matrix_file_gb"]
    ramp = _fio_ramp(rt)
    job_weight = rt + ramp + 1.8
    pending = _phase_estimates(plan, int(topo["cpu_cores"]), sel, gb_mode)
    initial_total_est_sec = _remaining_seconds(pending)
    plan["est_total_min"] = round(initial_total_est_sec / 60.0, 2)
    phase_timings = dict.fromkeys(pending, 0.0)
    done_weight, remaining_est_sec = 0.0, initial_total_est_sec
    fio_phases = {*FIO_JOB_COUNTS, "sustained_a", "sustained_b"}
    fio_actual, fio_expected, fio_scale = 0.0, 0.0, 1.0
    write_mbs = probe_w

    def finish(durations, step_weight=None):
        nonlocal done_weight, remaining_est_sec, fio_actual, fio_expected, fio_scale
        before = _remaining_seconds(pending)
        for phase, elapsed in durations.items():
            phase_timings[phase] += elapsed
            expected = pending[phase] if step_weight is None else step_weight
            pending[phase] = max(0.0, pending[phase] - expected)
            if phase in fio_phases and elapsed > 0:
                fio_actual += elapsed
                fio_expected += expected
                ratio = max(0.75, min(1.35, fio_actual / fio_expected))
                fio_scale = 0.6 * fio_scale + 0.4 * ratio
        remaining = dict(pending)
        if remaining["sustained_a"]:
            # The write job stays time-based. Adjust its setup allowance as the working set changes.
            remaining["sustained_a"] += 5.0 * (max(0.75, min(1.35, probe_w / write_mbs)) - 1.0)
        if remaining["meta"]:
            remaining["meta"] = _meta_estimate(write_mbs)
        for phase in fio_phases:
            remaining[phase] *= fio_scale
        done_weight += before - _remaining_seconds(pending)
        remaining_est_sec = _remaining_seconds(remaining)

    def format_eta(seconds):
        minutes, seconds = divmod(max(0, round(seconds)), 60)
        return f"{minutes}m {seconds:02d}s" if minutes else f"{seconds}s"

    def show_bar(msg_zh, msg_en, suffix="", force_100=False):
        pct = 100 if force_100 else min(99, round(done_weight * 100.0 / initial_total_est_sec))
        filled = round(24 * pct / 100.0)
        bar = "█" * filled + "░" * (24 - filled)
        ts = datetime.now(tz).strftime("%H:%M:%S")
        msg = msg_en if lang == "en" else msg_zh
        tail = f" {suffix}" if suffix else ""
        eta_str = " · ETA 0s" if force_100 else f" · ETA ~{format_eta(remaining_est_sec)}"
        print(f"{C_CYN}[{ts}]{C_RST} {C_GRN}[{bar}]{C_RST} {C_YEL}{pct:3d}%{C_RST}{C_CYN}{eta_str:<18}{C_RST} | {msg}{tail}", flush=True)

    def timed(function, *values):
        started = time.perf_counter()
        result = function(*values)
        return result, time.perf_counter() - started

    finish({"topo": time.perf_counter() - t_start})
    show_bar(
        f"预热测速 {probe_w:.1f} MB/s · {prof.upper()} ({topo['virt']}/{topo['arch']}) · 总预计 ~{format_eta(initial_total_est_sec)}",
        f"Probe {probe_w:.1f} MB/s · {prof.upper()} ({topo['virt']}/{topo['arch']}) · Total ETA ~{format_eta(initial_total_est_sec)}",
    )

    ioping_res = None
    if sel["ioping"]:
        show_bar("正在运行底层延迟基线测试 (ioping)...", "Running latency baseline (ioping)...")
        ioping_res, duration = timed(run_ioping_tests, work_dir)
        finish({"ioping": duration})
        show_bar("底层延迟基线测试 (ioping) 完成", "Latency baseline (ioping) completed")

    mfile, sfile = os.path.join(work_dir, "matrix.bin"), os.path.join(work_dir, "stress_50pct.bin")
    max_jobs = 16 if prof == "container" else 32

    matrix_specs = [
        ("SEQ1M_W_Q32", "write", "1M", 32, 4, io_direct, None, None),
        ("SEQ1M_R_Q1", "read", "1M", 1, 1, io_direct, None, None), ("SEQ1M_R_Q32", "read", "1M", 32, 4, io_direct, None, None),
        ("SEQ1M_W_Q1", "write", "1M", 1, 1, io_direct, None, None),
        ("RND4K_R_Q1", "randread", "4K", 1, 1, io_direct, None, None), ("RND4K_R_Q16", "randread", "4K", 16, 1, io_direct, None, None),
        ("RND4K_R_Q64", "randread", "4K", 64, 4, io_direct, None, None), ("RND4K_W_Q1", "randwrite", "4K", 1, 1, io_direct, None, None),
        ("RND4K_W_Q16", "randwrite", "4K", 16, 1, io_direct, None, None), ("RND4K_W_Q64", "randwrite", "4K", 64, 4, io_direct, None, None),
        ("RND8K_70_30", "randrw", "8K", 16, 2, io_direct, 70, None), ("RND16K_70_30", "randrw", "16K", 16, 2, io_direct, 70, None),
        ("SEQ128K_50_50", "rw", "128K", 16, 2, io_direct, 50, None), ("BUF1M_50_50", "rw", "1M", 16, 2, 0, 50, None),
    ]
    prod_specs = [
        ("OLTP_8K_Q32", "randrw", "8K", 32, 2, io_direct, 70, None), ("WEB_16K_Q8", "randrw", "16K", 8, 2, io_direct, 50, None),
        ("WAL_4K_FSYNC1", "write", "4K", 1, 1, io_direct, None, 1), ("CONG_4K_FSYNC4", "randwrite", "4K", 32, 2, io_direct, None, 4),
    ]
    conc_specs = [
        ("PT_SEED_16K_32T", "randread", "16K", 4, max_jobs, io_direct, None, None),
        ("PT_HASH_256K_16T", "read", "256K", 4, min(16, max_jobs), io_direct, None, None),
        ("BACKUP_64K_16T", "randrw", "64K", 4, min(16, max_jobs), io_direct, 50, None),
        ("BURST_4K_32T", "randrw", "4K", 1, max_jobs, io_direct, 70, None),
    ]

    def mark_buffered_fallback():
        nonlocal io_direct, ioe
        io_direct, ioe = 0, "py-buffered"
        plan.update(ioengine=ioe, direct=0, buffered_mode=True)

    def run_workloads(phase, specs, label_zh, label_en):
        nonlocal msz, write_mbs
        if not sel[phase]:
            return None
        rows = []
        first_weight = pending[phase] - job_weight * (len(specs) - 1)
        for idx, (name, rw, bs, qd, jobs, direct, mix, fsync) in enumerate(specs, 1):
            progress = f"[{idx}/{len(specs)}] {_fio_label(name)}"
            show_bar(f"{label_zh} {progress}...", f"{label_en} {progress}...")
            started = time.perf_counter()
            matrix_seed = name == "SEQ1M_W_Q32"
            direct = min(direct, io_direct)
            res = run_fio_job(name, mfile, msz, rw, bs, qd, jobs, rt, direct, mix, fsync,
                              ioengine=ioe, fallocate="none" if matrix_seed else None,
                              ramp_time=ramp, probe_write_mbs=write_mbs, on_buffered_fallback=mark_buffered_fallback)
            rows.append(res)
            if matrix_seed and not res.get("error"):
                if res.get("w_bw_mbs", 0) > 0:
                    write_mbs = res["w_bw_mbs"]
                # A slow short write can leave a smaller file than the planned matrix size.
                file_mib = _file_size(mfile) // 1024**2
                if file_mib:
                    msz = min(msz, file_mib / 1024)
                    plan["matrix_file_gb"] = msz
            weight = first_weight if idx == 1 else job_weight if idx < len(specs) else None
            finish({phase: time.perf_counter() - started}, weight)
            if res.get("error"):
                show_bar(f"{label_zh} {progress} 失败", f"{label_en} {progress} failed")
            else:
                show_bar(f"{label_zh} {progress} 完成", f"{label_en} {progress} done")
        return rows

    matrix_res = run_workloads("matrix", matrix_specs, "FIO 矩阵", "FIO Matrix")
    prod_res = run_workloads("prod", prod_specs, "生产模型", "Production")
    conc_res = run_workloads("concurrency", conc_specs, "小量多并发", "Concurrency")
    if os.path.exists(mfile):
        os.remove(mfile)

    sustained_res = None
    if sel["sustained"]:
        seq_sec, mix_sec = plan["sustained_seq_sec"], plan["sustained_mix_sec"]
        effective_gb = plan["stress_effective_gb"]
        dev_short = topo["iostat_dev"]
        seq_log = os.path.join(work_dir, "iostat_seq.log")
        mix_log = os.path.join(work_dir, "iostat_mix.log")
        show_bar(f"持久压测 A · 顺序写 ({effective_gb} GB, {seq_sec}s)...",
                 f"Endurance A · Sequential write ({effective_gb} GB, {seq_sec}s)...")
        started = time.perf_counter()
        with _sample_iostat(seq_log, dev_short, topo["mount_dev"], True, seq_sec) as timeline:
            sw = run_fio_job("SUSTAINED_50PCT_SEQ_W", sfile, effective_gb, "write", "1M", 16, 1, seq_sec,
                             io_direct, ioengine=ioe, fallocate="none", probe_write_mbs=write_mbs,
                             on_buffered_fallback=mark_buffered_fallback)
        finish({"sustained_a": time.perf_counter() - started})

        actual_written = (_num(sw.get("w_bytes")) or 0) if not sw.get("error") else 0
        actual_written_gb = actual_written / 1024**3
        min_mix_gb = min(1.0, effective_gb)
        phase_b_size_gb = max(min_mix_gb, round(min(effective_gb, actual_written_gb * 0.95), 2))
        plan["phase_b_size_gb"] = phase_b_size_gb
        mixed = []
        if int(phase_b_size_gb * 1024) * 1024**2 <= min(actual_written, _file_size(sfile)):
            show_bar(f"持久压测 B · 随机混合 ({phase_b_size_gb} GB, {mix_sec}s)...",
                     f"Endurance B · Random mixed I/O ({phase_b_size_gb} GB, {mix_sec}s)...")
            started = time.perf_counter()
            with _sample_iostat(mix_log, dev_short, topo["mount_dev"], False, mix_sec) as mixed:
                ms = run_fio_job("SUSTAINED_50PCT_MIX", sfile, phase_b_size_gb, "randrw", "8K", 32, 2, mix_sec,
                                 io_direct, 30, ioengine=ioe, fallocate="none", probe_write_mbs=write_mbs,
                                 on_buffered_fallback=mark_buffered_fallback)
            finish({"sustained_b": time.perf_counter() - started})
            if ms.get("error"):
                show_bar("持久压测 B 失败", "Endurance B failed")
            else:
                show_bar("持久压测 B 完成", "Endurance B completed")
        else:
            ms = {"name": "SUSTAINED_50PCT_MIX", "error": True, "reason": "insufficient_written_data"}
            finish({"sustained_b": 0.0})
            show_bar("已写入数据不足，跳过持久压测 B", "Endurance B skipped due to insufficient written data")
        if os.path.exists(sfile):
            os.remove(sfile)
        if sw.get("error"):
            timeline = []
        if ms.get("error"):
            mixed = []
        timeline += [{**point, "min": minute} for minute, point in enumerate(mixed, len(timeline) + 1)]
        sustained_res = {"seq_write": sw, "rand_mixed": ms, "timeline": timeline,
                         "summary": _endurance_summary(timeline)}

    net_res, ipq_res = None, None
    if sel["network"] or sel["ip_quality"]:
        show_bar("正在运行所选的网络和 IP 质量测试...", "Running selected connectivity and IP quality tests...")
        with ThreadPoolExecutor(max_workers=2) as pool:
            net_task = pool.submit(timed, run_global_network_tests, network_env) if sel["network"] else None
            ipq_task = pool.submit(timed, run_ip_quality_tests, public_ip, network_env) if sel["ip_quality"] else None
            net_res, net_time = net_task.result() if net_task else (None, 0.0)
            ipq_res, ipq_time = ipq_task.result() if ipq_task else (None, 0.0)
        finish({"network": net_time, "ip_quality": ipq_time})
        show_bar("网络和 IP 质量探测完成", "Connectivity and IP quality probes completed")

    meta_res, life_res = None, None
    if sel["meta"]:
        show_bar("正在运行 10,000 小文件元数据与 SMART/Ext4 寿命读取...", "Running 10,000-file metadata & SMART/Ext4 lifetime...")
        started = time.perf_counter()
        meta_res = run_metadata_bench(work_dir)
        life_res = collect_poweron_lifetime(topo["mount_dev"], topo["base_dev"], fs_type=topo.get("fs_type", "ext4"))
        finish({"meta": time.perf_counter() - started})
        show_bar("元数据与介质寿命检测完成", "Metadata & lifetime diagnostics completed")

    gb_res = None
    if gb_mode != "skip":
        gb_lbl = "Geekbench 5" if gb_mode == "gb5" else "Geekbench 6"
        show_bar(f"正在运行 {gb_lbl} CPU 单核/多核跑分...", f"Running {gb_lbl} CPU single/multi-core benchmark...")
        gb_res, duration = timed(run_geekbench, gb_mode, work_dir)
        finish({"geekbench": duration})
        show_bar(f"{gb_lbl} CPU 跑分完成", f"{gb_lbl} CPU benchmark completed")

    topo["effective_media"] = _effective_media(topo, ioping_res, matrix_res, plan["buffered_mode"])
    overselling_res = calc_overselling_index(topo, matrix_res, prod_res, sustained_res)
    disk_score_res = calc_disk_score(topo, ioping_res, matrix_res, prod_res, conc_res, sustained_res, meta_res)

    _, cleanup_sec = timed(thorough_cleanup, work_dir, args.target, True)
    cleaned_flag["done"] = True
    finish({"cleanup": cleanup_sec})
    actual_min = round((time.perf_counter() - t_start) / 60.0, 2)
    estimated_min = plan["est_total_min"]
    eta_accuracy = {"estimated_min": estimated_min, "actual_min": actual_min,
                    "delta_pct": round((actual_min - estimated_min) * 100.0 / max(estimated_min, 0.1), 1)}
    end_emo = random.choice(end_kaomojis)
    show_bar("全部测试已完成，环境已彻底清理干净！", "All tests completed & environment thoroughly cleaned!", suffix=end_emo, force_100=True)

    data = {
        "version": VERSION, "lang": lang, "site_url": args.site_url,
        "report_time": start_str, "elapsed_min": actual_min,
        "phase_timings": {phase: round(duration, 1) for phase, duration in phase_timings.items()},
        "eta_accuracy": eta_accuracy,
        "selected": sel, "plan": plan, "topology": topo, "geekbench": gb_res,
        "overselling": overselling_res, "disk_score": disk_score_res,
        "lifetime": life_res, "ioping": ioping_res, "matrix": matrix_res,
        "production": prod_res, "concurrency": conc_res, "sustained": sustained_res,
        "network": net_res, "ip_quality": ipq_res, "metadata": meta_res,
    }

    if args.upload_url:
        try:
            req = urllib.request.Request(
                args.upload_url, data=json.dumps(public_report(data), ensure_ascii=False, allow_nan=False).encode("utf-8"),
                headers={"Content-Type": "application/json", "User-Agent": "DiskQuality-CLI/1.2.0"}, method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                rj = json.loads(resp.read(8192).decode("utf-8"))
                if re.fullmatch(r"https?://[A-Za-z0-9.:-]+/r/[A-Za-z0-9_-]{6,32}", str(rj.get("url"))):
                    data["report_url"] = rj["url"]
                else:
                    raise ValueError("Invalid report URL")
        except Exception as e:
            print(f"{C_YEL}[WARN] Upload failed ({type(e).__name__}){C_RST}", flush=True)

    print("\n" + render_p2_ansi(data, lang=lang, site_url=args.site_url))
    if data.get("report_url"):
        print(f"\n{C_GRN}{L['done_msg']}{C_RST}\n{C_B}{C_CYN}{data['report_url']}{C_RST}\n")


def main():
    if sys.argv[1:] == ["--media-worker"]:
        options = json.load(sys.stdin)
        if options["data"] is not None:
            options["data"] = options["data"].encode()
        print(json.dumps(_urllib_fetch(**options)))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="zh", choices=["zh", "en"])
    ap.add_argument("--target")
    ap.add_argument("--minutes", type=float, default=10.0)
    for mod in ("ioping", "matrix", "prod", "concurrency", "sustained", "network", "ip_quality", "meta"):
        ap.add_argument(f"--{mod}", default="y")
    ap.add_argument("--geekbench", default="gb6", choices=["gb5", "gb6", "skip"])
    ap.add_argument("--profile", default="auto", choices=["auto", "dedicated", "vds", "vps", "container"])
    ap.add_argument("--probe-write-mbs", type=float, default=0.0)
    ap.add_argument("--probe-read-mbs", type=float, default=0.0)
    ap.add_argument("--estimate-only", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--estimate-cores", type=int, default=1, help=argparse.SUPPRESS)
    ap.add_argument("--resolve-target", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--storage-inventory", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--work-path", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--probe-only", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--work-pid", type=int, help=argparse.SUPPRESS)
    ap.add_argument("--site-url", default=DEFAULT_SITE_URL)
    ap.add_argument("--upload-url", default="")
    args = ap.parse_args()
    if args.upload_url and not re.fullmatch(r"(?:https://[a-zA-Z0-9.-]+|http://(?:localhost|127\.0\.0\.1|\[::1\]))(?::[0-9]+)?/[^\s]*", args.upload_url):
        ap.error("Upload requires HTTPS or loopback HTTP")
    if not math.isfinite(args.minutes) or args.minutes <= 0:
        ap.error("--minutes must be positive and finite")
    try:
        args.target = select_writable_target(args.target)
        if args.resolve_target:
            print(args.target)
            return
        if args.storage_inventory:
            print(json.dumps(discover_storage_inventory(args.target)))
            return
        _space_limits(args.target, not _is_root())
        if args.work_path or args.probe_only:
            if not args.work_pid or args.work_pid < 1:
                ap.error("A launcher PID is required")
            if args.work_path:
                print(_work_dir(args.target, args.work_pid))
            else:
                print(*_measure_probe_speed(_launcher_work_dir(args.target, args.work_pid)))
            return
    except (OSError, ValueError) as error:
        ap.error(str(error))
    if args.estimate_only:
        write_mbs = args.probe_write_mbs if math.isfinite(args.probe_write_mbs) and args.probe_write_mbs > 0 else 150.0
        plan = calc_adaptive_plan(args.target, args.minutes, write_mbs, profile=args.profile)
        _warn_disk_usage(plan, args.lang)
        selected = {k: getattr(args, k).lower() == "y" for k in
                    ("ioping", "matrix", "prod", "concurrency", "sustained", "network", "ip_quality", "meta")}
        estimates = _phase_estimates(plan, args.estimate_cores, selected, args.geekbench)
        core = estimates["ioping"] + sum(estimates[k] for k in FIO_JOB_COUNTS)
        sustained = estimates["sustained_a"] + estimates["sustained_b"]
        netip = max(estimates["network"], estimates["ip_quality"])
        print(*(f"{seconds / 60.0:.5f}" for seconds in
                (core, sustained, netip, estimates["meta"], estimates["geekbench"],
                 estimates["topo"] + estimates["cleanup"])),
              plan["stress_file_gb"], plan["stress_effective_gb"], plan["disk_total_gb"])
        return
    run_benchmark_cli(args)


if __name__ == "__main__":
    main()
