#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 arimrs — Strictly GNU AGPLv3-only; no relicensing permitted.
# ==============================================================================
# DiskQuality v1.2.0 — Bilingual PT / Storage / Backup VPS Objective Benchmark
# ==============================================================================
set -euo pipefail

SITE_URL="${DQ_SITE_URL:-https://test.sakurado.top}"
if [[ ! "$SITE_URL" =~ ^https://[a-zA-Z0-9.-]+(:[0-9]+)?$ ]]; then
    echo "DQ_SITE_URL must be an HTTPS origin" >&2
    exit 1
fi
SCRIPT_VERSION="v1.2.0"
SCRIPT_UPDATED="2026.12.17"
YELLOW='\033[1;33m'
GREEN='\033[1;32m'
CYAN='\033[1;36m'
RED='\033[1;31m'
RESET='\033[0m'

TARGET_DIR="/"
EXPLICIT_TARGET=0
SKIP_MOUNT_PROMPT=0
IS_ROOT=0
if (( EUID == 0 )); then IS_ROOT=1; fi
MINUTES="10"
AUTO_YES="0"
LANG_CODE=""
PROFILE_MODE="auto"
GB_CLI=""
usage_error() {
    printf 'DiskQuality: %s. See --help.\n' "$1" >&2
    exit 2
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -m|--minutes|-d|--dir|-l|--lang|-p|--profile|-gb|--gb|--geekbench)
            [[ -n "${2:-}" && "$2" != -* ]] || usage_error "Missing or invalid value for $1" ;;
    esac
    case "$1" in
        -y|--yes) AUTO_YES="1"; shift ;;
        -m|--minutes) MINUTES="$2"; shift 2 ;;
        -d|--dir) TARGET_DIR="$2"; EXPLICIT_TARGET=1; shift 2 ;;
        --skip-mount-prompt) SKIP_MOUNT_PROMPT=1; shift ;;
        -l|--lang) LANG_CODE="$2"; shift 2 ;;
        -p|--profile) PROFILE_MODE="$2"; shift 2 ;;
        -gb|--gb|--geekbench) GB_CLI="$2"; shift 2 ;;
        -h|--help)
            cat << 'HELP'
DiskQuality Usage:
  bash <(curl -sL https://test.sakurado.top) [options]

Options:
  -l, --lang <zh|en>                         Language (zh or en)
  -d, --dir <path>                           Target directory (root: /, non-root: HOME, PWD, /tmp)
  -m, --minutes <N>                          Total time budget in minutes (default: 10)
  -p, --profile <auto|dedicated|vds|vps|container>  Server architecture scheduling profile (default: auto)
  --gb, --geekbench <gb5|gb6|skip>           CPU benchmark mode (default: gb6)
  -y, --yes                                  Non-interactive mode (accept defaults)
  --skip-mount-prompt                        Discover storage and keep the default target
HELP
            exit 0
            ;;
        *) usage_error "Unknown option $1" ;;
    esac
done

case "$LANG_CODE" in ""|zh|en) ;; *) usage_error "Invalid --lang" ;; esac
case "$PROFILE_MODE" in auto|dedicated|vds|vps|container) ;; *) usage_error "Invalid --profile" ;; esac
case "$GB_CLI" in
    ""|1|gb6|GB6|2|gb5|GB5|3|n|N|skip|SKIP|0) ;;
    *) usage_error "Invalid --geekbench" ;;
esac

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 is required / 需要 Python 3。" >&2
    exit 1
fi

python3 -c '
import math, sys
try:
    minutes = float(sys.argv[1])
except ValueError:
    sys.exit(1)
sys.exit(not (math.isfinite(minutes) and minutes > 0))
' "$MINUTES" || usage_error "Invalid --minutes"

RUN_TMP=$(python3 -c 'import tempfile; print(tempfile.mkdtemp(prefix="diskquality_", dir="/tmp"))')
TMP_CORE="$RUN_TMP/core.py"
WORK_DIR=""
WORK_PATTERN=""
TEMP_MOUNT_DIR=""
BENCH_PID=""

fetch_url() {
    local url="$1" timeout="$2" dest="$3"
    if command -v curl >/dev/null 2>&1; then
        curl -q -fsSLm "$timeout" --proto "=https" -o "$dest" -- "$url" && return 0
    fi
    if command -v wget >/dev/null 2>&1; then
        wget --https-only -q -T "$timeout" -t 1 -O "$dest" -- "$url" && return 0
    fi
    python3 -c '
import shutil, sys, urllib.request
class SecureRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if newurl.startswith("https://"):
            return super().redirect_request(req, fp, code, msg, headers, newurl)
urllib.request.install_opener(urllib.request.build_opener(SecureRedirect()))
with urllib.request.urlopen(sys.argv[1], timeout=float(sys.argv[2])) as response, open(sys.argv[3], "wb") as file:
    shutil.copyfileobj(response, file)
' "$url" "$timeout" "$dest"
}

release_temporary_mount() {
    [[ -n "$TEMP_MOUNT_DIR" ]] || return 0
    sync 2>/dev/null || true
    umount "$TEMP_MOUNT_DIR" 2>/dev/null || true
    if rmdir "$TEMP_MOUNT_DIR" 2>/dev/null; then
        TEMP_MOUNT_DIR=""
    else
        printf 'Temporary mount cleanup failed / 临时挂载清理失败 · %s\n' "$TEMP_MOUNT_DIR" >&2
        return 1
    fi
}

cleanup_env() {
    local code=$?
    trap '' INT TERM HUP
    if [[ -n "$BENCH_PID" ]]; then
        kill -TERM "$BENCH_PID" 2>/dev/null || true
        wait "$BENCH_PID" 2>/dev/null || true
    fi
    if [[ -n "$WORK_PATTERN" ]]; then
        pkill -u "$(id -u)" -9 -f "$WORK_PATTERN" 2>/dev/null || true
    fi
    if [[ -n "$WORK_DIR" ]] && ! rm -rf -- "$WORK_DIR" 2>/dev/null; then
        printf 'Workspace cleanup failed / 测试目录清理失败 · %s\n' "$WORK_DIR" >&2
        if [[ $code -eq 0 ]]; then code=1; fi
    fi
    if ! release_temporary_mount && [[ $code -eq 0 ]]; then
        code=1
    fi
    rm -rf -- "$RUN_TMP" 2>/dev/null || true
    if [[ $code -eq 130 || $code -eq 143 ]]; then
        if [[ "${LANG_CODE:-zh}" == "en" ]]; then
            echo -e "\n${YELLOW}[Abort Cleanup] Cleaned up ${WORK_DIR} and temporary scripts safely (´• ω •\`)${RESET}" >&2
        else
            echo -e "\n${YELLOW}[中断清理] 已彻底清理临时路径 ${WORK_DIR} 与临时脚本文件 (´• ω •\`)${RESET}" >&2
        fi
    fi
    trap - EXIT
    exit "$code"
}
trap cleanup_env EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

read_tty() {
    local prompt="$1"
    REPLY_INPUT=""
    if (true </dev/tty) 2>/dev/null; then
        printf "${YELLOW}%s${RESET}" "$prompt" > /dev/tty
        IFS= read -r REPLY_INPUT < /dev/tty || REPLY_INPUT=""
    else
        printf "${YELLOW}%s${RESET}" "$prompt" >&2
        IFS= read -r REPLY_INPUT || REPLY_INPUT=""
    fi
}

frame_open() {
    local title="$1" columns="$2" rule
    printf -v rule '%*s' "$((53 - columns))" ''
    printf '%b╭─%b %s %b%s╮%b\n' "$CYAN" "$GREEN" "$title" "$CYAN" "${rule// /─}" "$RESET"
}
frame_row() {
    printf '%b│%b %b%s%b  %s\n' "$CYAN" "$RESET" "$GREEN" "$1" "$RESET" "$2"
}
frame_close() {
    local rule
    printf -v rule '%56s' ''
    printf '%b╰%s╯%b\n' "$CYAN" "${rule// /─}" "$RESET"
}

printf '%b╭─%b DiskQuality %b─╮%b\n' "$CYAN" "$GREEN" "$CYAN" "$RESET"

START_KAOMOJIS=(
    '(ﾉ◕ヮ◕)ﾉ*:･ﾟ✧' '( •̀ ω •́ )✧' '(๑•̀ㅂ•́)و✧' 'ヾ(•ω•`)o'
    '(o´ω`o)ﾉ' '٩(｡•́‿•̀｡)۶' '(*^▽^*)' '(☆▽☆)'
    'ヽ(✿ﾟ▽ﾟ)ノ' '(｡･ω･｡)ﾉ♡' '(*≧ω≦)' '(づ￣ 3￣)づ'
    '٩(ˊᗜˋ*)و' '✧*｡٩(ˊᗜˋ*)و✧*｡' '(￣▽￣)ノ' 'o(*￣▽￣*)ブ'
    '(≧▽≦)/' 'ヾ(≧▽≦*)o' "(●'◡'●)" 'ヽ(•̀ω•́ )ゝ'
)
START_EMO="${START_KAOMOJIS[$((RANDOM % ${#START_KAOMOJIS[@]}))]}"

# 1. Language Selection at Startup
if [[ -z "$LANG_CODE" ]]; then
    if [[ "$AUTO_YES" == "1" ]]; then
        LANG_CODE="zh"
    else
        read_tty "Select Language / 选择语言 [1=简体中文 (默认), 2=English]: "
        LANG_ANS="$REPLY_INPUT"
        if [[ "$LANG_ANS" == "2" || "$LANG_ANS" =~ ^[Ee][Nn]$ ]]; then
            LANG_CODE="en"
        else
            LANG_CODE="zh"
        fi
    fi
fi

if [[ "$LANG_CODE" == "en" ]]; then
    echo -e "${CYAN}PT / Storage / Backup VPS Objective Benchmark (50% Adaptive Capacity · ${MINUTES}-Min Budget) ${START_EMO}${RESET}"
    frame_open "Run details" 11
    frame_row "Version" "${SCRIPT_VERSION} (${SCRIPT_UPDATED})"
    frame_row "Command" "bash <(curl -sL ${SITE_URL})"
else
    echo -e "${CYAN}PT / 大盘 / 备份机全维度客观测评（50% 容量自适应 · ${MINUTES} 分钟预算）${START_EMO}${RESET}"
    frame_open "运行信息" 8
    frame_row "脚本版本" "${SCRIPT_VERSION} (${SCRIPT_UPDATED})"
    frame_row "一键命令" "bash <(curl -sL ${SITE_URL})"
fi

# Live Taipei Time & Run Counter (Total / Today)
TPE_TIME=$(TZ='Asia/Taipei' date '+%Y-%m-%d %H:%M:%S' 2>/dev/null || date -u '+%Y-%m-%d %H:%M:%S')
TOTAL_RUNS="—"
TODAY_RUNS="—"
STATS_JSON=""
if fetch_url "${SITE_URL}/api/v1/stats?hit=1" 3 "$RUN_TMP/stats.json" 2>/dev/null; then
    STATS_JSON=$(<"$RUN_TMP/stats.json")
fi
if [[ -n "$STATS_JSON" ]]; then
    _t=$(printf '%s' "$STATS_JSON" | sed -n 's/.*"taipei_time"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p')
    _tot=$(printf '%s' "$STATS_JSON" | sed -n 's/.*"total_runs"[[:space:]]*:[[:space:]]*\([0-9]*\).*/\1/p')
    _tod=$(printf '%s' "$STATS_JSON" | sed -n 's/.*"today_runs"[[:space:]]*:[[:space:]]*\([0-9]*\).*/\1/p')
    [[ "$_t" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}[[:space:]][0-9:]{8}$ ]] && TPE_TIME="$_t"
    [[ -n "$_tot" ]] && TOTAL_RUNS="$_tot"
    [[ -n "$_tod" ]] && TODAY_RUNS="$_tod"
fi

if [[ "$LANG_CODE" == "en" ]]; then
    frame_row "Taipei Time" "${TPE_TIME}"
    frame_row "Runs" "${TOTAL_RUNS} total · ${TODAY_RUNS} today"
    frame_close
    echo ""
    echo -e "${CYAN}[Acknowledgments & Upstream Tools]${RESET}"
    echo "  · fio (https://github.com/axboe/fio) | ioping (https://github.com/koct9i/ioping) | Geekbench (https://www.geekbench.com)"
    echo "  · sysstat (https://github.com/sysstat/sysstat) | smartmontools (https://www.smartmontools.org) | e2fsprogs"
    echo "  · IPPure (https://ippure.com) | IP2Location (https://www.ip2location.io) | ping0.cc | ProxyCheck | Scamalytics"
    echo "  · Cloudflare Speed (https://speed.cloudflare.com) | CacheFly (https://www.cachefly.com)"
    echo "  · Credits: NodeQuality (github.com/LloydAsp/NodeQuality) | HardwareQuality & IPQuality (github.com/xykt)"
else
    frame_row "台北时间" "${TPE_TIME}"
    frame_row "运行次数" "累计 ${TOTAL_RUNS} 次 · 今日 ${TODAY_RUNS} 次"
    frame_close
    echo ""
    echo -e "${CYAN}【致谢与底层检测工具原站】${RESET}"
    echo "  · fio (https://github.com/axboe/fio) | ioping (https://github.com/koct9i/ioping) | Geekbench (https://www.geekbench.com)"
    echo "  · sysstat (https://github.com/sysstat/sysstat) | smartmontools (https://www.smartmontools.org) | e2fsprogs"
    echo "  · IPPure (https://ippure.com) | IP2Location (https://www.ip2location.io) | ping0.cc | ProxyCheck | Scamalytics"
    echo "  · Cloudflare Speed (https://speed.cloudflare.com) | CacheFly (https://www.cachefly.com)"
    echo "  · 致敬项目：NodeQuality (github.com/LloydAsp/NodeQuality) | HardwareQuality & IPQuality (github.com/xykt)"
fi
echo ""

# Resolve a writable target before any package installation.
TARGET_ARGS=()
if [[ "$EXPLICIT_TARGET" == 1 ]]; then TARGET_ARGS=(--target "$TARGET_DIR"); fi
SCRIPT_DIR=""
if [[ -n "${BASH_SOURCE[0]:-}" ]]; then SCRIPT_DIR=$(dirname -- "${BASH_SOURCE[0]}"); fi
if [[ -n "$SCRIPT_DIR" && -f "$SCRIPT_DIR/disk_bench_core.py" ]]; then
    cp "$SCRIPT_DIR/disk_bench_core.py" "$TMP_CORE"
elif ! fetch_url "${SITE_URL}/core.py" 45 "$TMP_CORE"; then
    echo "Could not fetch the DiskQuality engine / 无法下载 DiskQuality 引擎。" >&2
    exit 1
fi
TARGET_DIR=$(python3 "$TMP_CORE" --resolve-target "${TARGET_ARGS[@]}")

# 4. Platform Detection & Pre-flight Dependency Check (Dedicated / VDS / KVM / LXC / OpenVZ / Multi-Arch)
ARCH_NAME=$(uname -m 2>/dev/null || echo "unknown")
VIRT_RAW=$(systemd-detect-virt 2>/dev/null || true)
[[ -z "$VIRT_RAW" ]] && VIRT_RAW="unknown"
VIRT_RAW="${VIRT_RAW%%$'\n'*}"
EST_PROFILE="$PROFILE_MODE"
if [[ -f /.dockerenv ]] || [[ -d /proc/vz && ! -d /proc/bc ]] || [[ "$VIRT_RAW" =~ ^(lxc|openvz|docker|podman|systemd-nspawn|wsl)$ ]]; then
    [[ "$EST_PROFILE" == "auto" ]] && EST_PROFILE="container"
    PLAT_TAG="CONTAINER (${VIRT_RAW}/${ARCH_NAME})"
elif [[ "$VIRT_RAW" =~ ^(none|unknown)$ ]] && ! grep -q ' hypervisor' /proc/cpuinfo 2>/dev/null; then
    [[ "$EST_PROFILE" == "auto" ]] && EST_PROFILE="dedicated"
    PLAT_TAG="DEDICATED (Bare-Metal/${ARCH_NAME})"
else
    [[ "$EST_PROFILE" == "auto" ]] && EST_PROFILE="vps"
    PLAT_TAG="VM (${VIRT_RAW}/${ARCH_NAME})"
fi

MISSING_CMDS=()
MISSING_PKGS=()
check_dep() {
    if ! command -v "$1" >/dev/null 2>&1; then
        MISSING_CMDS+=("$1"); MISSING_PKGS+=("$2")
    fi
}
check_dep "fio" "fio"
check_dep "ioping" "ioping"
check_dep "iostat" "sysstat"
check_dep "smartctl" "smartmontools"
check_dep "tune2fs" "e2fsprogs"

install_tools() {
    local -a admin=("$@")
    if command -v apt-get >/dev/null 2>&1; then
        DEBIAN_FRONTEND=noninteractive "${admin[@]}" apt-get update -qq \
            && DEBIAN_FRONTEND=noninteractive "${admin[@]}" apt-get install -y -qq "${MISSING_PKGS[@]}"
    elif command -v dnf >/dev/null 2>&1; then
        "${admin[@]}" dnf install -y -q "${MISSING_PKGS[@]}"
    elif command -v yum >/dev/null 2>&1; then
        "${admin[@]}" yum install -y -q "${MISSING_PKGS[@]}"
    elif command -v apk >/dev/null 2>&1; then
        "${admin[@]}" apk add --no-cache "${MISSING_PKGS[@]}"
    elif command -v pacman >/dev/null 2>&1; then
        "${admin[@]}" pacman -S --needed --noconfirm "${MISSING_PKGS[@]}"
    elif command -v zypper >/dev/null 2>&1; then
        "${admin[@]}" zypper -n install -y "${MISSING_PKGS[@]}"
    else
        return 1
    fi
}

ADMIN=()
CAN_INSTALL="$IS_ROOT"
if [[ "$IS_ROOT" == 0 ]]; then
    echo "Non-Root / Box Mode · 非 Root / 共享主机模式"
    if command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
        ADMIN=(sudo -n)
        CAN_INSTALL=1
    fi
fi
if (( ${#MISSING_CMDS[@]} )); then
    echo "Optional tools missing / 缺少可选工具 · ${MISSING_CMDS[*]}"
    if [[ "$CAN_INSTALL" == 1 ]]; then
        INSTALL_ANS=y
        if [[ "$AUTO_YES" == 0 ]]; then
            read_tty "Install optional tools [y] or continue with built-in Python fallback (no install) [N / Enter] / 安装可选工具 [y] 或直接使用 Python [N/回车]: "
            INSTALL_ANS="$REPLY_INPUT"
        fi
        if [[ "$INSTALL_ANS" =~ ^[Yy]$ ]] && install_tools "${ADMIN[@]}"; then
            MISSING_CMDS=()
        fi
    fi
    if (( ${#MISSING_CMDS[@]} )); then
        echo "Continuing with available tools and built-in Python fallbacks / 使用现有工具和内置 Python 方案继续。"
    fi
fi
echo ""

# Read the benchmark engine's storage inventory before the speed probe.
MEDIA_EN=""
MEDIA_ZH=""
if [[ "$EXPLICIT_TARGET" == 0 ]]; then
    python3 "$TMP_CORE" --storage-inventory --target "$TARGET_DIR" > "$RUN_TMP/inventory.json"
    python3 - "$RUN_TMP/inventory.json" > "$RUN_TMP/inventory.fields" <<'PYTHON'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as file:
    inventory = json.load(file)

def emit(*values):
    sys.stdout.buffer.write(("\0".join(str(value) for value in values) + "\0").encode())

emit(int(bool(inventory["hybrid_detected"] or inventory["mounted_data_disks"] or inventory["unmounted_disks"])))
for kind, disks in (("system", [inventory["target_disk"]]), ("data", inventory["mounted_data_disks"]),
                    ("unmounted", inventory["unmounted_disks"])):
    for disk in disks:
        media = "Hybrid (SSD+HDD)" if disk["media"] == "Hybrid" else disk["media"]
        emit(kind, disk["dev"], disk["mountpoint"], disk["fstype"], media, disk["size_gb"])
PYTHON
    DATA_PATHS=()
    MOUNT_DEVS=()
    MOUNT_FILESYSTEMS=()
    UNMOUNTED_COUNT=0
    {
        IFS= read -r -d '' SHOW_INVENTORY
        if [[ "$SHOW_INVENTORY" == 1 ]]; then
            frame_open "Storage & Hybrid Disk Discovery" 31
            frame_row "存储与混合磁盘发现" ""
        fi
        while IFS= read -r -d '' kind && IFS= read -r -d '' dev && IFS= read -r -d '' mountpoint \
              && IFS= read -r -d '' fs && IFS= read -r -d '' media && IFS= read -r -d '' size; do
            case "$kind" in
                system)
                    MEDIA_EN="$media"
                    MEDIA_ZH="$media"
                    if [[ "$SHOW_INVENTORY" == 1 ]]; then
                        frame_row "Default / 默认" "$(printf '%s · %s GiB · %q' "$media" "$size" "$mountpoint")"
                    fi
                    ;;
                data)
                    DATA_PATHS+=("$mountpoint")
                    frame_row "Mounted / 已挂载" "$(printf '%s · %s GiB · %q' "$media" "$size" "$mountpoint")"
                    ;;
                unmounted)
                    UNMOUNTED_COUNT=$((UNMOUNTED_COUNT + 1))
                    display_fs="$fs"
                    if [[ "$fs" == "unformatted" ]]; then display_fs="unformatted / 未格式化"; fi
                    frame_row "Unmounted / 未挂载" "$(printf '%q · %s GiB · %s · %s' "$dev" "$size" "$media" "$display_fs")"
                    if [[ "$IS_ROOT" == 1 ]] && command -v mount >/dev/null 2>&1 && command -v umount >/dev/null 2>&1; then
                        case "$fs" in
                            ext2|ext3|ext4|xfs|btrfs|ntfs|ntfs3|exfat)
                                MOUNT_DEVS+=("$dev")
                                MOUNT_FILESYSTEMS+=("$fs")
                                ;;
                        esac
                    fi
                    ;;
            esac
        done
        if [[ "$SHOW_INVENTORY" == 1 ]]; then frame_close; fi
    } < "$RUN_TMP/inventory.fields"

    if (( UNMOUNTED_COUNT > 0 )); then
        if [[ "$IS_ROOT" == 0 ]]; then
            echo "  Mounting requires root. An administrator can mount a formatted disk for a later run."
            echo "  挂载需要 root 权限，可请管理员提前挂载已格式化的磁盘。"
        fi
        if (( ${#MOUNT_DEVS[@]} < UNMOUNTED_COUNT )) && [[ "$IS_ROOT" == 1 ]]; then
            echo "  Temporary mounting requires mount/umount and a recognized filesystem. Raw disks are skipped."
            echo "  临时挂载需要 mount/umount 和可识别的文件系统。未格式化的磁盘将跳过。"
        fi
    fi
    if (( UNMOUNTED_COUNT > 0 )) && [[ "$AUTO_YES" == 0 && "$SKIP_MOUNT_PROMPT" == 0 ]]; then
        printf '  [0 / Enter] Skip mounting, test default disk / 跳过挂载，测试默认磁盘 · %q\n' "$TARGET_DIR"
        for i in "${!DATA_PATHS[@]}"; do
            printf '  [%d] Benchmark mounted disk / 测试已挂载磁盘 · %q\n' "$((i + 1))" "${DATA_PATHS[i]}"
        done
        for i in "${!MOUNT_DEVS[@]}"; do
            printf '  [m%d] Mount for this run / 仅为本次测试临时挂载 · %q\n' "$((i + 1))" "${MOUNT_DEVS[i]}"
        done
        read_tty "Storage target / 测试目标 [0]: "
        choice="$REPLY_INPUT"
        for i in "${!DATA_PATHS[@]}"; do
            if [[ "$choice" == "$((i + 1))" ]]; then
                TARGET_DIR="${DATA_PATHS[i]}"
                MEDIA_EN=""
                MEDIA_ZH=""
                break
            fi
        done
        for i in "${!MOUNT_DEVS[@]}"; do
            if [[ "$choice" != "m$((i + 1))" ]]; then continue; fi
            dev="${MOUNT_DEVS[i]}"
            fs="${MOUNT_FILESYSTEMS[i]}"
            if ! python3 "$TMP_CORE" --storage-inventory --target "$TARGET_DIR" | python3 -c '
import json, sys
rows = json.load(sys.stdin)["unmounted_disks"]
sys.exit(0 if any(row["dev"] == sys.argv[1] and row["fstype"] == sys.argv[2] for row in rows) else 1)
' "$dev" "$fs"; then
                echo "  Disk is no longer available for temporary mounting / 磁盘已无法临时挂载。" >&2
                break
            fi
            name="${dev##*/}"
            name="${name//[^a-zA-Z0-9_-]/_}"
            candidate="/tmp/diskquality_mnt_${name}_$$"
            mount_options="nosuid,nodev"
            case "$fs" in
                ntfs|ntfs3|exfat) mount_options+=",uid=0,gid=0,umask=077" ;;
            esac
            if mkdir -m 700 -- "$candidate"; then
                TEMP_MOUNT_DIR="$candidate"
                if mount -o "$mount_options" "$dev" "$TEMP_MOUNT_DIR" \
                   && python3 "$TMP_CORE" --work-path --work-pid "$$" --target "$TEMP_MOUNT_DIR" >/dev/null; then
                    TARGET_DIR="$TEMP_MOUNT_DIR"
                    MEDIA_EN=""
                    MEDIA_ZH=""
                else
                    echo "  Temporary mount unavailable. Using the default disk / 临时挂载不可用，继续测试默认磁盘。" >&2
                    release_temporary_mount || true
                fi
            fi
            break
        done
    fi
fi
PENDING_WORK_DIR=$(python3 "$TMP_CORE" --work-path --work-pid "$$" --target "$TARGET_DIR")
mkdir -m 700 -- "$PENDING_WORK_DIR"
WORK_DIR="$PENDING_WORK_DIR"
WORK_PATTERN=$(python3 -c 'import re, sys; print(re.sub(r"[][\\.^$*+?{}()|]", lambda m: chr(92) + m[0], sys.argv[1]))' "$WORK_DIR")

# Time a 64 MiB incompressible write and read with the engine's aligned I/O.
python3 "$TMP_CORE" --probe-only --work-pid "$$" --target "$TARGET_DIR" > "$RUN_TMP/probe.txt" &
BENCH_PID=$!
wait "$BENCH_PID"
BENCH_PID=""
read -r PROBE_W_MBS PROBE_R_MBS < "$RUN_TMP/probe.txt"
CPU_CORES=$(python3 -c 'import os; print(len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1)')
ESTIMATES=$(python3 "$TMP_CORE" --estimate-only --estimate-cores "$CPU_CORES" --lang "$LANG_CODE" \
    --target "$TARGET_DIR" --minutes "$MINUTES" --profile "$EST_PROFILE" --probe-write-mbs "$PROBE_W_MBS")
read -r EST_CORE_MIN EST_SUST_MIN EST_NETIP_MIN EST_META_MIN EST_GB_MIN EST_BASE_MIN STRESS_EST_GB STRESS_EFFECTIVE_GB DISK_TOTAL_GB <<< "$ESTIMATES"

display_minutes() {
    awk -v minutes="$1" 'BEGIN { printf "%.1f", minutes }'
}

ask_yn() {
    local result_var="$1" prompt="$2"
    if [[ "$AUTO_YES" == "1" ]]; then
        printf '%b%s%by\n' "$YELLOW" "$prompt" "$RESET" >&2
        REPLY_INPUT=y
    else
        read_tty "$prompt"
    fi
    if [[ "$REPLY_INPUT" =~ ^[Nn]$ ]]; then
        printf -v "$result_var" '%s' n
    else
        printf -v "$result_var" '%s' y
    fi
}

if [[ "$LANG_CODE" == "en" ]]; then
    frame_open "Disk profile" 12
    frame_row "Capacity" "${DISK_TOTAL_GB} GB${MEDIA_EN:+ · $MEDIA_EN} · Endurance cap ${STRESS_EST_GB} GB"
    frame_row "Quick probe" "W ${PROBE_W_MBS} MB/s · R ${PROBE_R_MBS} MB/s"
    frame_close
    ask_yn RUN_CORE "1/5 Run Disk Performance Suite (ioping + FIO 14-item + fsync + PT/Backup Concurrency, ~$(display_minutes "$EST_CORE_MIN")m) (default y) [Y/n]: "
    ask_yn RUN_SUSTAINED "2/5 Run 50% Adaptive Capacity Endurance (${STRESS_EFFECTIVE_GB} GB working set) + iostat (~$(display_minutes "$EST_SUST_MIN")m) (default y) [Y/n]: "
    ask_yn RUN_NETIP "3/5 Run Global Connectivity, Bulk Download & IP Quality / Denial Risk (~$(display_minutes "$EST_NETIP_MIN")m) (default y) [Y/n]: "
    ask_yn RUN_META "4/5 Run Filesystem Metadata (10,000 files) & SMART / Ext4 Lifetime (~$(display_minutes "$EST_META_MIN")m) (default y) [Y/n]: "
    if [[ -n "$GB_CLI" || "$AUTO_YES" == "1" ]]; then
        GB_ANS="1"
    else
        read_tty "5/5 CPU Benchmark (Geekbench Full Single/Multi-Core, ~$(display_minutes "$EST_GB_MIN")m) [1=GB6 (default), 2=GB5, 3=Skip]: "
        GB_ANS="$REPLY_INPUT"
        GB_ANS="${GB_ANS:-1}"
    fi
else
    frame_open "硬盘画像" 8
    frame_row "容量" "${DISK_TOTAL_GB} GB${MEDIA_ZH:+ · $MEDIA_ZH} · 持久压测上限 ${STRESS_EST_GB} GB"
    frame_row "实测预热" "写 ${PROBE_W_MBS} MB/s · 读 ${PROBE_R_MBS} MB/s"
    frame_close
    ask_yn RUN_CORE "1/5 运行 综合硬盘性能组（ioping 延迟 + FIO 14项 + 生产 fsync + PT/备份多并发，约 $(display_minutes "$EST_CORE_MIN") 分钟）（回车默认 y）[Y/n]："
    ask_yn RUN_SUSTAINED "2/5 运行 50% 容量自适应持久压测（工作集 ${STRESS_EFFECTIVE_GB} GB）+ 逐分钟 iostat（约 $(display_minutes "$EST_SUST_MIN") 分钟）（回车默认 y）[Y/n]："
    ask_yn RUN_NETIP "3/5 运行 国际互联延迟、大文件下行与 IP 质量 / 被拒访问概率（约 $(display_minutes "$EST_NETIP_MIN") 分钟）（回车默认 y）[Y/n]："
    ask_yn RUN_META "4/5 运行 文件系统元数据（10,000 小文件）与 SMART / Ext4 通电寿命（约 $(display_minutes "$EST_META_MIN") 分钟）（回车默认 y）[Y/n]："
    if [[ -n "$GB_CLI" || "$AUTO_YES" == "1" ]]; then
        GB_ANS="1"
    else
        read_tty "5/5 CPU 性能测试（Geekbench 完整单核/多核跑分，约 $(display_minutes "$EST_GB_MIN") 分钟）[1=GB6 (回车默认), 2=GB5, 3=跳过]："
        GB_ANS="$REPLY_INPUT"
        GB_ANS="${GB_ANS:-1}"
    fi
fi

[[ -n "$GB_CLI" ]] && GB_ANS="$GB_CLI"
case "$GB_ANS" in
    2|gb5|GB5) GB_MODE="gb5" ;;
    3|n|N|skip|SKIP|0) GB_MODE="skip" ;;
    1|gb6|GB6) GB_MODE="gb6" ;;
    *) usage_error "Invalid Geekbench selection" ;;
esac

RUN_IOPING="$RUN_CORE"; RUN_MATRIX="$RUN_CORE"; RUN_PROD="$RUN_CORE"; RUN_CONC="$RUN_CORE"
RUN_NET="$RUN_NETIP"; RUN_IPQ="$RUN_NETIP"

EST_TOTAL_MIN=$(awk -v base="$EST_BASE_MIN" -v c="$RUN_CORE" -v cm="$EST_CORE_MIN" \
    -v s="$RUN_SUSTAINED" -v sm="$EST_SUST_MIN" -v n="$RUN_NETIP" -v nm="$EST_NETIP_MIN" \
    -v m="$RUN_META" -v mm="$EST_META_MIN" -v g="$GB_MODE" -v gm="$EST_GB_MIN" 'BEGIN {
    t=base; if(c=="y") t+=cm; if(s=="y") t+=sm; if(n=="y") t+=nm;
    if(m=="y") t+=mm; if(g!="skip") t+=gm; printf "%.2f", t
}')

if [[ "$LANG_CODE" == "en" ]]; then
    echo -e "\n${CYAN}>>> Estimated Total Runtime: ~${EST_TOTAL_MIN} min (${PLAT_TAG} · ${DISK_TOTAL_GB} GB${MEDIA_EN:+ $MEDIA_EN} · CPU: ${GB_MODE}). Launching engine...${RESET}"
else
    echo -e "\n${CYAN}>>> 预计总执行时间：约 ${EST_TOTAL_MIN} 分钟（${PLAT_TAG} · ${DISK_TOTAL_GB} GB${MEDIA_ZH:+ $MEDIA_ZH} · CPU: ${GB_MODE}），正在启动测评引擎...${RESET}"
fi

python3 "$TMP_CORE" \
    --lang "$LANG_CODE" --target "$TARGET_DIR" --minutes "$MINUTES" --work-pid "$$" \
    --ioping "$RUN_IOPING" --matrix "$RUN_MATRIX" --prod "$RUN_PROD" \
    --concurrency "$RUN_CONC" --sustained "$RUN_SUSTAINED" \
    --network "$RUN_NET" --ip_quality "$RUN_IPQ" --meta "$RUN_META" \
    --geekbench "$GB_MODE" --profile "$PROFILE_MODE" --probe-write-mbs "$PROBE_W_MBS" --probe-read-mbs "$PROBE_R_MBS" \
    --site-url "$SITE_URL" --upload-url "${SITE_URL}/api/v1/record" &
BENCH_PID=$!
BENCH_STATUS=0
wait "$BENCH_PID" || BENCH_STATUS=$?
BENCH_PID=""
exit "$BENCH_STATUS"
