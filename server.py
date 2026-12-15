#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 arimrs — Strictly GNU AGPLv3-only; no relicensing permitted.
"""
DiskQuality v1.1.2 (2026.12.15) — Telemetry Studio & API Server (Bilingual zh/en)
- Interactive dashboard, shareable infographic, and six-page paginated terminal report
- Hardened against Stored XSS, search-engine indexing, referrer leakage, and unmasked IP storage
- Persistent report storage by default (DQ_TTL_SECONDS=0; optional TTL if > 0)
"""

import os
import re
import sys
import time
import json
import html
import shlex
import signal
import secrets
import string
import tempfile
import math
import stat
import ipaddress
from contextlib import contextmanager
import threading
import importlib
from importlib.util import spec_from_file_location
from datetime import datetime, timezone, timedelta
from pathlib import Path
from queue import SimpleQueue
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import ModuleType
from typing import NamedTuple
from urllib.parse import parse_qs, quote

VERSION = "v1.1.2 (2026.12.15)"
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DQ_DATA_DIR", os.path.join(APP_DIR, "data"))
IP_DATA_DIR = os.path.join(DATA_DIR, "ip")
STATS_FILE = os.environ.get("DQ_STATS_FILE", os.path.join(APP_DIR, "run_stats.json"))
SITE_URL = os.environ.get("DQ_SITE_URL", "https://test.sakurado.top").rstrip("/")
if not re.fullmatch(r"https?://[A-Za-z0-9.-]+(?::[0-9]{1,5})?", SITE_URL):
    raise ValueError("Invalid DQ_SITE_URL origin")
HOST = os.environ.get("DQ_HOST", "0.0.0.0")
PORT = int(os.environ.get("DQ_PORT", "8765"))
TTL_SECONDS = int(os.environ.get("DQ_TTL_SECONDS", "0"))
MAX_REPORTS = int(os.environ.get("DQ_MAX_REPORTS", "0"))
MAX_IP_BYTES = 512 * 1024
MAX_BODY_BYTES = 256 * 1024
TAIPEI_TZ = timezone(timedelta(hours=8))

os.makedirs(IP_DATA_DIR, exist_ok=True)
sys.path.insert(0, APP_DIR)

_RATE_LOCK = threading.Lock()
_RATE_MAP = {}
_STATS_RATE_MAP = {}
_STATS_LOCK = threading.Lock()
_RELOAD_LOCK = threading.Lock()
_RELOAD_INTERVAL = 1.5
_LAST_RELOAD_CHECK = float("-inf")
_RUNTIME_FILES = tuple(Path(APP_DIR) / name for name in (
    "disk_bench_core.py", "run.sh", "web/telemetry.css", "web/telemetry.js", "ipquality_svg.py",
))
_CORE_MODULE = "_diskquality_runtime_core"
_FAILED_MTIMES = None


class _Runtime(NamedTuple):
    core: ModuleType
    ipquality_svg: ModuleType
    core_py: bytes
    run_sh: bytes
    css: str
    js: str
    mtimes: tuple
    reloaded_at: str


_RUNTIME = None


class _CoreSource:
    """Resolve the staged module to the exact source bytes in the new snapshot."""

    def __init__(self, source):
        self.source = source

    def find_spec(self, fullname, path=None, target=None):
        if fullname == _CORE_MODULE:
            return spec_from_file_location(fullname, _RUNTIME_FILES[0], loader=self)
        return None

    def exec_module(self, module):
        exec(compile(self.source, module.__file__, "exec"), module.__dict__)


def _reload_core(source):
    # importlib.reload mutates its argument. Use a fresh module so old requests
    # retain their original globals even if execution fails partway through.
    previous = sys.modules.get(_CORE_MODULE)
    candidate = ModuleType(_CORE_MODULE)
    loader = _CoreSource(source)
    sys.modules[_CORE_MODULE] = candidate
    sys.meta_path.insert(0, loader)
    try:
        candidate = importlib.reload(candidate)
        # Check the rendering entry points before serving the new generation.
        sample = {"topology": {}}
        sections = candidate.build_sections(sample)
        candidate.render_ansi_to_svg_str(sections["full"])
        candidate.render_visual_card_svg(sample)
        candidate.render_nodeseek_md(sample)
        candidate.render_standard_md(sample)
        return candidate
    except (Exception, SystemExit):
        if previous is None:
            sys.modules.pop(_CORE_MODULE, None)
        else:
            sys.modules[_CORE_MODULE] = previous
        raise
    finally:
        sys.meta_path.remove(loader)


def _reload_ip_renderer(source):
    # Stage a fresh module so a failed reload leaves in-flight requests intact.
    module = ModuleType("ipquality_svg")
    module.__file__ = str(_RUNTIME_FILES[-1])
    exec(compile(source, module.__file__, "exec"), module.__dict__)
    _render_ip(module, "IPQuality")
    return module


def _render_ip(renderer, report):
    svg = renderer.render(report)
    if not svg.startswith("<svg "):
        raise ValueError("Invalid SVG")
    return svg


def reload_runtime(force=False):
    """Return a consistent runtime, keeping the last good generation on failure."""
    global _RUNTIME, _LAST_RELOAD_CHECK, _FAILED_MTIMES
    if not force and time.monotonic() - _LAST_RELOAD_CHECK < _RELOAD_INTERVAL:
        return _RUNTIME
    if not _RELOAD_LOCK.acquire(blocking=force or _RUNTIME is None):
        return _RUNTIME
    try:
        now = time.monotonic()
        if not force and now - _LAST_RELOAD_CHECK < _RELOAD_INTERVAL:
            return _RUNTIME
        _LAST_RELOAD_CHECK = now
        mtimes = None
        try:
            mtimes = tuple(path.stat().st_mtime_ns for path in _RUNTIME_FILES)
            if not force and _RUNTIME and mtimes in (_RUNTIME.mtimes, _FAILED_MTIMES):
                return _RUNTIME
            source, launcher, css, js, ip_source = (path.read_bytes() for path in _RUNTIME_FILES)
            if mtimes != tuple(path.stat().st_mtime_ns for path in _RUNTIME_FILES):
                raise OSError("Runtime files changed while being read")
            site = SITE_URL.encode("utf-8")
            launcher = re.sub(rb"https://(?:your-domain\.example|test\.sakurado\.top)", lambda _: site, launcher)
            css, js = css.decode("utf-8"), js.decode("utf-8")
            same_core = _RUNTIME and mtimes[0] == _RUNTIME.mtimes[0] and source == _RUNTIME.core_py
            renderer = _reload_ip_renderer(ip_source)
            core = _RUNTIME.core if same_core else _reload_core(source)
            _RUNTIME = _Runtime(core, renderer, source, launcher, css, js, mtimes, datetime.now(timezone.utc).isoformat())
            _FAILED_MTIMES = None
        except (Exception, SystemExit) as exc:
            print(f"DiskQuality runtime reload failed: {exc}", file=sys.stderr, flush=True)
            if _RUNTIME is None:
                raise
            # Retry transient filesystem failures on later requests.
            _FAILED_MTIMES = None if isinstance(exc, OSError) else mtimes
        return _RUNTIME
    finally:
        _RELOAD_LOCK.release()


reload_runtime(force=True)


def _install_reload_signal():
    if not hasattr(signal, "SIGHUP"):
        return
    requests = SimpleQueue()

    def reload_on_signal():
        while True:
            requests.get()
            reload_runtime(force=True)

    signal.signal(signal.SIGHUP, lambda *_: requests.put(None))
    threading.Thread(target=reload_on_signal, name="diskquality-reload", daemon=True).start()


def safe_json_for_script(obj):
    """Prevent </script> breakout / Stored XSS when embedding JSON inside <script>."""
    return (
        json.dumps(obj, ensure_ascii=False)
        .replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _mask_ip_str(val):
    return reload_runtime().core.mask_address(val)


def sanitize_report_payload(data):
    try:
        # Check even discarded fields before projecting onto the public schema.
        def validate(value, depth=0):
            if depth > 12:
                raise ValueError
            if isinstance(value, dict):
                if len(value) > 128:
                    raise ValueError
                for child in value.values():
                    validate(child, depth + 1)
            elif isinstance(value, list):
                if len(value) > 512:
                    raise ValueError
                for child in value:
                    validate(child, depth + 1)
            elif isinstance(value, float) and not math.isfinite(value):
                raise ValueError
        validate(data)
        clean = reload_runtime().core.public_report(data)
        clean["site_url"] = SITE_URL
        return clean
    except (ValueError, TypeError, RecursionError, OverflowError):
        return None


def _allow(handler, buckets, limit):
    peer = ipaddress.ip_address(handler.client_address[0])
    if peer.is_loopback and os.getenv("DQ_TRUST_LOOPBACK_PROXY") == "1":
        try:
            peer = ipaddress.ip_address(handler.headers.get("X-Real-IP", ""))
        except ValueError:
            pass
    key = str(peer)
    now = time.monotonic()
    with _RATE_LOCK:
        if len(buckets) >= 8192 and key not in buckets:
            for old in list(buckets):
                if buckets[old][-1] <= now - 60:
                    del buckets[old]
            if len(buckets) >= 8192:
                return False
        times = [t for t in buckets.get(key, ()) if t > now - 60]
        if len(times) >= limit:
            return False
        buckets[key] = times + [now]
        return True


_STORE_LOCK = threading.Lock()
STORE_LIMIT = int(os.getenv("DQ_STORE_LIMIT", "10000"))


@contextmanager
def _directory(ip):
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    fd = os.open(DATA_DIR, flags)
    try:
        if ip:
            child = os.open("ip", flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def _store(raw, ip):
    suffix = ".ansi" if ip else ".json"
    with _STORE_LOCK, _directory(ip) as directory:
        space = os.fstatvfs(directory)
        if space.f_bavail * space.f_frsize < 256 * 1024**2 + len(raw):
            raise OSError("Low free space")
        with os.scandir(directory) as entries:
            if sum(entry.name.endswith(suffix) for entry in entries) >= STORE_LIMIT:
                raise OSError("Report quota reached")
        temp = "." + secrets.token_hex(16)
        fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            rid = ("".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(10))
                   if ip else secrets.token_urlsafe(12))
            os.link(temp, rid + suffix, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
            return rid
        finally:
            os.unlink(temp, dir_fd=directory)
            os.fsync(directory)


def _read_report(rid, ip=False):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{6,32}", rid):
        raise FileNotFoundError
    name = rid + (".ansi" if ip else ".json")
    limit = MAX_IP_BYTES if ip else MAX_BODY_BYTES
    with _directory(ip) as directory:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit or info.st_nlink != 1:
                raise FileNotFoundError
            age = time.time() - info.st_mtime
            if TTL_SECONDS > 0 and age >= TTL_SECONDS:
                raise FileNotFoundError
            raw = stream.read(limit + 1)
            if len(raw) > limit:
                raise ValueError
            return raw.decode("utf8"), max(0, int(TTL_SECONDS - age)) if TTL_SECONDS else 0


def _clean_ansi(runtime, report):
    if not report.strip() or len(report.splitlines()) > 400 or report.count("\x1b") > 4096:
        raise ValueError
    lines = []
    for line in report.splitlines():
        if len(line) > 2048:
            raise ValueError
        plain = runtime.ipquality_svg.CSI.sub("", line)
        if "\x1b" in plain or len(plain) > 320:
            raise ValueError
        clean = runtime.core.public_text(plain)
        if clean == "[redacted]":
            raise ValueError
        lines.append(line if plain == clean else clean)
    cleaned = "\n".join(lines)
    if not runtime.ipquality_svg.CSI.sub("", cleaned).strip():
        raise ValueError
    return cleaned


def get_or_hit_stats(hit=False):
    now_tpe = datetime.now(TAIPEI_TZ)
    today_str = now_tpe.strftime("%Y-%m-%d")
    time_str = now_tpe.strftime("%Y-%m-%d %H:%M:%S")
    with _STATS_LOCK:
        st = {"total": 0, "today_date": today_str, "today": 0}
        try:
            with open(STATS_FILE, encoding="utf8", opener=lambda path, flags: os.open(path, flags | os.O_NOFOLLOW)) as stream:
                current = json.load(stream)
            st.update(total=int(current["total"]), today_date=str(current["today_date"]), today=int(current["today"]))
        except (OSError, KeyError, TypeError, ValueError):
            pass
        if st["today_date"] != today_str:
            st["today_date"] = today_str
            st["today"] = 0
        if hit:
            st["total"] += 1
            st["today"] += 1
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile("w", dir=os.path.dirname(STATS_FILE) or ".", delete=False) as stream:
                    temp_path = stream.name
                    json.dump(st, stream)
                os.replace(temp_path, STATS_FILE)
            except OSError:
                if temp_path:
                    try:
                        os.unlink(temp_path)
                    except OSError:
                        pass
        return {
            "taipei_time": time_str,
            "today_date": st["today_date"],
            "total_runs": st["total"],
            "today_runs": st["today"],
        }


def cleanup_expired():
    if TTL_SECONDS <= 0 and MAX_REPORTS <= 0:
        return
    now = time.time()
    for ip in (False, True):
        try:
            with _directory(ip) as directory:
                entries = []
                for name in os.listdir(directory):
                    if not name.endswith(".ansi" if ip else ".json"):
                        continue
                    mt = os.stat(name, dir_fd=directory, follow_symlinks=False).st_mtime
                    if TTL_SECONDS > 0 and now - mt >= TTL_SECONDS:
                        os.unlink(name, dir_fd=directory)
                    else:
                        entries.append((mt, name))
                if MAX_REPORTS > 0:
                    for _, name in sorted(entries)[:-MAX_REPORTS]:
                        os.unlink(name, dir_fd=directory)
        except OSError:
            continue


def _janitor():
    while True:
        time.sleep(60)
        cleanup_expired()


if TTL_SECONDS > 0 or MAX_REPORTS > 0:
    threading.Thread(target=_janitor, daemon=True).start()


def load_valid_report(rid):
    try:
        raw, remaining = _read_report(rid)
        return sanitize_report_payload(json.loads(raw, parse_constant=lambda _: None)), remaining
    except (OSError, ValueError, RecursionError):
        return None, 0


_LANGUAGE_PICKER = """
<div class="chips lang-switch" role="group" data-label-aria="language">
  <button type="button" class="chip" data-lang="zh" lang="zh-CN">中</button>
  <button type="button" class="chip" data-lang="en" lang="en">EN</button>
</div>"""
_BRAND = '<a class="brand" href="/"><span class="brand-mark" aria-hidden="true"></span>DiskQuality</a>'
_REPO_LINK = '<a href="https://github.com/arimrs/DiskQuality" rel="noreferrer">github.com/arimrs/DiskQuality</a>'
_FAVICON = "data:image/svg+xml," + quote(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
    '<rect width="32" height="32" rx="8" fill="#163530"/>'
    '<path d="M5 17h5l4-7 5 12 4-7h4" fill="none" stroke="#79ecc6" stroke-width="2" stroke-linejoin="round"/>'
    '</svg>'
)


def _studio_html(lang, title, body, payload, runtime, private=False):
    privacy = ('<meta name="robots" content="noindex, nofollow, noarchive">\n'
               '<meta name="referrer" content="no-referrer">') if private else ""
    # Legacy uploads may contain non-finite numbers from Python's JSON encoder.
    # Convert them to null, and prevent HTML script tokenizer state changes on any '<'.
    serial = safe_json_for_script(payload)
    if re.search(r"NaN|Infinity", serial):
        serial = safe_json_for_script(json.loads(serial, parse_constant=lambda _: None))
    serial = serial.replace("<", r"\u003c").encode("utf-8", "backslashreplace").decode("utf-8")
    return f"""<!DOCTYPE html>
<html lang="{'zh-CN' if lang == 'zh' else 'en'}">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
{privacy}
<title>{runtime.core._svg_escape(title)}</title>
<link rel="icon" type="image/svg+xml" href="{_FAVICON}">
<style>{runtime.css}</style>
</head>
<body>{body}
<div class="toast" id="toast" role="status"></div>
<script id="payload" type="application/json">{serial}</script>
<script>{runtime.js}</script>
</body></html>"""


_HOME_FEATURES = (
    ("dash", """<path d="M13 52H247M13 36H247M13 20H247" stroke="#26384d"/>
<path d="M14 53L39 42 60 47 81 29 101 33 128 18 148 23 169 13 189 28 217 20 246 15V60H14Z" fill="#173a38"/>
<path d="M14 53L39 42 60 47 81 29 101 33 128 18 148 23 169 13 189 28 217 20 246 15" stroke="#5df0b5" stroke-width="2" fill="none"/>
<path d="M14 52L39 50 60 55 81 53 101 51 128 48 148 51 169 42 189 46 217 32 246 35" stroke="#eeb359" stroke-dasharray="4 3" fill="none"/>"""),
    ("card", """<rect x="13" y="10" width="234" height="50" rx="6" fill="#172131" stroke="#33455c"/>
<circle cx="46" cy="35" r="15" fill="none" stroke="#314157" stroke-width="4"/>
<path d="M46 20a15 15 0 1 1-15 15" fill="none" stroke="#67e6b4" stroke-width="4" stroke-linecap="round"/>
<path d="M77 25h32m-32 10h23m-23 10h37" stroke="#769bb1" stroke-width="2" stroke-linecap="round"/>
<path d="m140 34 12-14 23 0 9 14-13 16h-19Z" fill="#264b56" stroke="#6bd7f1"/>
<path d="M203 44h27m-27-10h21m-21-10h12" stroke="#b7a2fa" stroke-width="3" stroke-linecap="round"/>"""),
    ("terminal", """<rect x="13" y="10" width="234" height="50" rx="6" fill="#161d29" stroke="#33455c"/>
<path d="M13 23H247" stroke="#33455c"/>
<circle cx="23" cy="17" r="2" fill="#c78696"/><circle cx="31" cy="17" r="2" fill="#d1a775"/><circle cx="39" cy="17" r="2" fill="#78aa9a"/>
<path d="m24 33 5 4-5 4m9 1h9" fill="none" stroke="#6ee7b7" stroke-width="1.6"/>
<path d="M53 34h82m-82 9h62m-62 9h98" stroke="#738aa5" stroke-width="2" stroke-linecap="round"/>
<rect x="187" y="29" width="42" height="9" rx="3" fill="#265f53"/><rect x="176" y="43" width="53" height="9" rx="3" fill="#384c6e"/>"""),
)


def render_home_html(runtime=None):
    runtime = runtime or reload_runtime()
    core = runtime.core
    st = get_or_hit_stats(hit=False)
    command = f"bash <(curl -sL {shlex.quote(SITE_URL)})"
    version = html.escape(core.VERSION)
    features = "".join(
        f'<article class="panel view-feature"><h3 data-label="{key}"></h3>'
        f'<svg viewBox="0 0 260 70" aria-hidden="true">{graphic}</svg>'
        f'<p data-label="{key}Desc"></p></article>' for key, graphic in _HOME_FEATURES
    )
    credits = "".join(
        f'<a class="tag-link" href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">{html.escape(name)}</a>'
        for name, url in core.TOOL_CREDITS
    )
    languages = _LANGUAGE_PICKER.replace(">中<", ">ZH<")
    body = f"""
<div class="wrap">
<header class="site-head">{_BRAND}<span class="pill green mono">{version}</span>{languages}</header>
<main>
  <section class="home-hero">
    <div class="home-intro">
      <p class="kicker" data-label="objective"></p>
      <h1>DiskQuality</h1>
      <p class="lede" data-label="intro"></p>
      <div class="stats">
        <div class="stat"><span data-label="taipei"></span><b id="taipei-clock">{st['taipei_time']}</b></div>
        <div class="stat"><span data-label="totalRuns"></span><b>{st['total_runs']}</b></div>
        <div class="stat"><span data-label="todayRuns"></span><b>{st['today_runs']}</b></div>
      </div>
    </div>
    <div class="panel builder">
      <div class="section-head"><h2 data-label="builder"></h2></div>
      <div class="command"><code id="command">{html.escape(command)}</code>
        <button class="button primary" id="copy-command" type="button" data-label="copy">复制</button></div>
      <div class="builder-groups" id="command-options"></div>
    </div>
  </section>
  <section class="home-section">
    <div class="section-head"><h2 data-label="showcase"></h2></div>
    <div class="home-views">{features}</div>
  </section>
  <section class="home-section">
    <div class="section-head"><h2 data-label="dimensions"></h2></div>
    <div class="bento" id="dimensions"></div>
  </section>
  <section class="home-section">
    <div class="section-head"><h2 data-label="credits"></h2></div>
    <div class="tags">{credits}</div>
  </section>
  <p class="privacy" data-label="privacy"></p>
</main>
<footer>{_REPO_LINK}</footer>
</div>"""
    return _studio_html("zh", f"DiskQuality {core.VERSION}", body, {
        "lang": "zh", "command": command, "taipei": st["taipei_time"],
    }, runtime)


def render_report_html(rid, data, rem_sec, runtime=None):
    runtime = runtime or reload_runtime()
    core = runtime.core
    # Reports rendered directly and old files on disk share the same privacy boundary as uploads.
    topo = core._mapping(data.get("topology"))
    data = sanitize_report_payload({**data, "topology": dict(topo)})
    lang = core._report_lang(data, None)
    data["report_url"] = f"{SITE_URL}/r/{rid}"
    sections = core.build_sections(data, lang=lang, site_url=SITE_URL)
    pages = core.REPORT_PAGES
    artwork = "".join(
        f'<template id="art-{key}">{core.render_ansi_to_svg_str(sections[key], title=label)}</template>'
        for key, label in zip(pages, core.I18N[lang]["tabs"])
    )
    card = core.render_visual_card_svg(data, lang=lang, site_url=SITE_URL)
    topo = data["topology"]
    masked_ip = topo["masked_ip"]
    platform = " · ".join(str(topo[key]) for key in ("profile", "virt", "arch") if topo.get(key))
    version = data.get("version") or core.VERSION
    sample = '<span class="pill cyan" data-label="sample"></span>' if data.get("sample_preview") is True else ""
    mode_tabs = "".join(
        f'<button class="chip" type="button" aria-controls="{target}"><span class="view-icon" aria-hidden="true">{icon}</span>'
        f'<span data-label="{label}"></span></button>'
        for target, icon, label in (("dashboard", "✦", "dash"), ("card-view", "▧", "card"), ("terminal-view", "⌘", "terminal"))
    )
    actions = "".join(
        f'<button type="button" class="button{" primary" if key == "png" else ""}" data-action="{key}" data-label="{key}"></button>'
        for key in ("text", "nodeseek", "markdown", "png", "svg", "json")
    )
    terminal_tabs = "".join('<button type="button" class="chip"></button>' for _ in pages)
    body = f"""
<div class="wrap">
<header class="site-head report-head">
  {_BRAND}
  <div class="identity">
    <span class="pill green mono">{core._svg_escape(masked_ip)}</span>
    <span class="pill violet">{core._svg_escape(platform or "—")}</span>
    <span class="pill mono">{core._svg_escape(version)}</span>
    <span class="pill" id="retention"></span>{sample}
  </div>{_LANGUAGE_PICKER}
</header>
<main>
  <div class="studio-nav">
    <nav class="views" id="mode-tabs" data-label-aria="views">{mode_tabs}</nav>
    <div class="actions">{actions}</div>
  </div>
  <div class="dashboard" id="dashboard">
    <section class="panel hardware" id="hardware"></section>
    <section class="kpis" id="kpis"></section>
    <section class="highlights" id="highlights"></section>
    <div class="analytics">
      <section class="panel">
        <div class="section-head"><h2 data-label="radar"></h2></div>
        <div class="chart-host radar-chart" id="radar"></div>
      </section>
      <section class="panel">
        <div class="section-head"><h2 data-label="endurance"></h2></div>
        <div class="chart-summary tags" id="endurance-summary"></div>
        <div class="chart-host endurance-chart" id="endurance"></div>
      </section>
    </div>
    <section class="panel">
      <div class="section-head"><h2 data-label="fio"></h2></div>
      <div class="fio-controls" id="fio-controls"></div><div id="fio-content"></div>
    </section>
    <section class="panel">
      <div class="section-head"><h2 data-label="net"></h2></div><div class="net-layout" id="net-content"></div>
    </section>
    <section class="panel">
      <div class="section-head"><h2 data-label="meta"></h2></div><div class="meta-layout" id="meta-content"></div>
    </section>
  </div>
  <section class="panel art-panel" id="card-view" hidden><div class="viewport" id="card-art"></div></section>
  <section class="panel art-panel" id="terminal-view" hidden>
    <div class="terminal-nav">
      <nav class="chips" id="terminal-tabs" data-label-aria="terminalTabs">{terminal_tabs}</nav>
      <div>
        <button type="button" class="button" id="terminal-prev" data-label-aria="prev">‹</button>
        <span class="terminal-index mono" id="terminal-index"></span>
        <button type="button" class="button" id="terminal-next" data-label-aria="next">›</button>
      </div>
    </div>
    <div class="viewport terminal-art" id="terminal-art"></div>
  </section>
</main>
<footer>{_REPO_LINK}<span data-label="keyboard"></span></footer>
</div>
<template id="art-card">{card}</template>{artwork}"""
    plan = core._mapping(data.get("plan"))
    sustained = core._mapping(core._module(data, "sustained"))
    phases = [core._sequential(point, plan) for point in core._rows(sustained.get("timeline"))]
    payload = {
        "lang": lang, "data": data, "rid": rid, "pages": pages, "phases": phases,
        "regions": {country: core.I18N["en"][region] for country, region in core._HUB_REGIONS.items()},
        "ttl": max(1, (rem_sec + 59) // 60) if TTL_SECONDS > 0 else None,
        "exports": {
            "text": core.strip_ansi(sections["full"]),
            "nodeseek": core.render_nodeseek_md(data, lang=lang, site_url=SITE_URL),
            "markdown": core.render_standard_md(data, lang=lang, site_url=SITE_URL),
        },
    }
    return _studio_html(lang, f"DiskQuality · {masked_ip}", body, payload, runtime, private=True)


def _missing_report_html():
    if TTL_SECONDS > 0:
        mins = max(1, (TTL_SECONDS + 59) // 60)
        en = f"Report Expired &amp; Destroyed (TTL: {mins} min)"
        zh = f"报告已过期销毁（保留 {mins} 分钟）"
    else:
        en = "Report Not Found"
        zh = "报告不存在或已被移除"
    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><title>410 Gone</title>
<style>body{{background:#080c12;color:#eef5ff;font-family:system-ui,sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0}}
.box{{background:#111824;border:1px solid #243349;border-radius:14px;padding:30px 36px;text-align:center;max-width:520px}}h2{{color:#fb758f;margin-top:0}}a{{color:#58d2ff}}</style></head>
<body><div class="box"><h2>{en}</h2>
<p>{zh}</p><p><a href="/">Home / 返回首页</a></p></div></body></html>"""


def _missing_report_text():
    if TTL_SECONDS > 0:
        return f"Report expired and destroyed ({max(1, (TTL_SECONDS + 59) // 60)}m TTL)."
    return "Report not found."


class Handler(BaseHTTPRequestHandler):
    server_version = "DiskQuality"
    sys_version = ""

    def send_error(self, code, message=None, explain=None):
        self.close_connection = True
        self._send(code, "Request rejected", "text/plain")

    def log_message(self, fmt, *args): pass

    def _send(self, code, body, ctype="text/html; charset=utf-8", cache="no-store", extra_headers=None):
        nonce = secrets.token_urlsafe(18)
        if ctype.startswith("text/html") and isinstance(body, str):
            before, separator, after = body.rpartition("<script>")
            if separator:
                body = before + f'<script nonce="{nonce}">' + after
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        if ctype.startswith("text/html"):
            self.send_header(
                "Content-Security-Policy",
                f"default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-{nonce}'; img-src blob: data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
            )
        elif ctype.startswith("image/svg+xml"):
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; sandbox")
        if extra_headers:
            for hk, hv in extra_headers.items():
                self.send_header(hk, hv)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(b)

    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        try:
            return self._get()
        except (ValueError, TypeError, ArithmeticError, LookupError, AttributeError, RecursionError):
            return self._send(500, "Cannot render report", "text/plain")

    def _get(self):
        runtime = reload_runtime()
        core = runtime.core
        path = self.path.split("?", 1)[0]
        ua = (self.headers.get("User-Agent") or "").lower()
        if path == "/robots.txt":
            return self._send(200, "User-agent: *\nDisallow: /r/\nDisallow: /api/\n", "text/plain; charset=utf-8", cache="public, max-age=3600")
        if path == "/healthz":
            reports = sum(file.is_file() for file in Path(DATA_DIR).glob("*.json"))
            health = {"ok": True, "version": core.VERSION, "reports": reports, "reloaded_at": runtime.reloaded_at}
            return self._send(200, json.dumps(health), "application/json")
        if path == "/run.sh" or (path == "/" and ("curl" in ua or "wget" in ua or "raw=1" in self.path)):
            return self._send(200, runtime.run_sh, "text/plain; charset=utf-8", cache="no-cache")
        if path == "/core.py":
            return self._send(200, runtime.core_py, "text/plain; charset=utf-8", cache="no-cache")
        if path == "/api/v1/stats":
            hit = "hit=1" in self.path
            hit = hit and _allow(self, _STATS_RATE_MAP, 10)
            return self._send(200, json.dumps(get_or_hit_stats(hit=hit)), "application/json", cache="no-store")
        if path == "/": return self._send(200, render_home_html(runtime), "text/html; charset=utf-8", cache="no-store")

        priv_hdrs = {"X-Robots-Tag": "noindex, nofollow, noarchive"}
        ip_match = re.fullmatch(r"/ip/([A-Za-z0-9_-]{6,32})(\.svg)?", path)
        if ip_match:
            rid, suffix = ip_match.groups()
            if not suffix:
                return self._send(302, "", extra_headers={"Location": f"/ip/{rid}.svg"})
            try:
                report = _clean_ansi(runtime, _read_report(rid, True)[0])
                svg = _render_ip(runtime.ipquality_svg, report)
            except FileNotFoundError:
                return self._send(404, "Not Found", "text/plain")
            except (OSError, ValueError):
                return self._send(404, "Not Found", "text/plain")
            return self._send(200, svg, "image/svg+xml; charset=utf-8",
                              cache="no-store", extra_headers=priv_hdrs)

        m_psvg = re.match(r"^/r/([A-Za-z0-9_-]{6,32})/(card|full|overview|disk|endurance|netip|meta)\.svg$", path)
        if m_psvg:
            rid, sec_key = m_psvg.group(1), m_psvg.group(2)
            d, rem = load_valid_report(rid)
            if not d: return self._send(410, _missing_report_text(), "text/plain; charset=utf-8", extra_headers=priv_hdrs)
            d["report_url"] = f"{SITE_URL}/r/{rid}"
            if sec_key == "card":
                svg = core.render_visual_card_svg(d, lang=d.get("lang", "zh"), site_url=SITE_URL)
            else:
                secs = core.build_sections(d, lang=d.get("lang", "zh"), site_url=SITE_URL)
                svg = core.render_ansi_to_svg_str(secs[sec_key])
            return self._send(200, svg, "image/svg+xml; charset=utf-8", cache="no-store, no-cache, must-revalidate", extra_headers=priv_hdrs)

        m_svg = re.match(r"^/r/([A-Za-z0-9_-]{6,32})\.svg$", path)
        if m_svg:
            rid = m_svg.group(1)
            d, rem = load_valid_report(rid)
            if not d: return self._send(410, _missing_report_text(), "text/plain; charset=utf-8", extra_headers=priv_hdrs)
            d["report_url"] = f"{SITE_URL}/r/{rid}"
            return self._send(200, core.render_ansi_to_svg_str(core.render_p2_ansi(d, site_url=SITE_URL)), "image/svg+xml; charset=utf-8", cache="no-store, no-cache, must-revalidate", extra_headers=priv_hdrs)

        m_r = re.match(r"^/r/([A-Za-z0-9_-]{6,32})$", path)
        if m_r:
            rid = m_r.group(1)
            d, rem = load_valid_report(rid)
            if not d: return self._send(410, _missing_report_html(), extra_headers=priv_hdrs)
            return self._send(200, render_report_html(rid, d, rem, runtime), cache="no-store, no-cache, must-revalidate", extra_headers=priv_hdrs)
        return self._send(404, "Not Found", "text/plain")

    def do_POST(self):
        path, _, query = self.path.partition("?")
        if path not in ("/api/ip/upload", "/api/v1/record", "/api/upload"):
            return self._send(404, "Not Found", "text/plain")
        if not _allow(self, _RATE_MAP, 5):
            return self._send(429, "Rate limit", "text/plain", extra_headers={"Retry-After": "60"})
        ip = path == "/api/ip/upload"
        limit = MAX_IP_BYTES if ip else MAX_BODY_BYTES
        lengths = self.headers.get_all("Content-Length", [])
        if ("Transfer-Encoding" in self.headers or len(lengths) != 1
                or not re.fullmatch("[0-9]{1,12}", lengths[0]) or int(lengths[0]) == 0):
            return self._send(400, "Invalid length", "text/plain")
        length = int(lengths[0])
        if length > limit:
            return self._send(413, "Report too large", "text/plain")
        runtime = reload_runtime()
        try:
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError
            if ip:
                report = _clean_ansi(runtime, raw.decode("utf8"))
                _render_ip(runtime.ipquality_svg, report)
                raw = report.encode("utf8")
            else:
                data = sanitize_report_payload(json.loads(raw.decode("utf8")))
                if not data:
                    raise ValueError
                raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
                if len(raw) > limit:
                    return self._send(413, "Report too large", "text/plain")
                runtime.core.render_visual_card_svg(data)
                runtime.core.build_sections(data)
        except (ValueError, RecursionError, TypeError, AttributeError, ArithmeticError, LookupError, OSError):
            return self._send(400, "Invalid report", "text/plain")
        try:
            rid = _store(raw, ip)
        except OSError:
            return self._send(507, "Cannot store report", "text/plain")
        url = f"{SITE_URL}/ip/{rid}.svg" if ip else f"{SITE_URL}/r/{rid}"
        if ip and ("text" in parse_qs(query).get("format", []) or "text/plain" in self.headers.get("Accept", "").lower()):
            return self._send(200, url + "\n", "text/plain; charset=utf-8")
        result = {"ok": True, "id": rid, "url": url}
        if not ip:
            result["ttl_seconds"] = TTL_SECONDS
        return self._send(200, json.dumps(result), "application/json")


class ReportServer(ThreadingHTTPServer):
    slots = threading.BoundedSemaphore(12)

    def process_request(self, request, client_address):
        if not self.slots.acquire(False):
            self.shutdown_request(request)
            return
        try:
            request.settimeout(10)
            super().process_request(request, client_address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


if __name__ == "__main__":
    _install_reload_signal()
    cleanup_expired()
    ReportServer((HOST, PORT), Handler).serve_forever()
