"""Hosted Gruvbox Dark report export for the unofficial IPQuality fork.

Added by Codex 2026-12-14 under XYCS-1.0. Not an official xykt release.
Original project https://github.com/xykt/IPQuality
"""
import re
import unicodedata
from html import escape

FONT = '"Hack Nerd Font", "Hack Nerd Font Mono", "Hack", "Noto Sans Mono CJK SC", monospace'
INK = "#ebdbb2"
COLORS = ("#a89984", "#fb4934", "#b8bb26", "#fabd2f", "#83a598", "#d3869b", "#8ec07c", INK)
BADGES = ("#1d2021", "#4c211e", "#3b4420", "#4a3c1a", "#303c40", "#442e38", "#293e34", "#504945")
CSI = re.compile(r"(\x1b\[[0-9;?]*[A-Za-z])")
HEADING = re.compile(r"^(?:[一二三四五六]、|[1-6]\. )")
CELL, STEP, PAD = 14.5, 37, 26


def columns(text):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def spans(line):
    fg, bg, bold, underline = INK, None, False, False
    for part in CSI.split(line):
        if not CSI.fullmatch(part):
            part = part.replace("\x1b", "")
            if part:
                yield part, fg, bg, bold, underline
        elif part.endswith("m"):
            for arg in part[2:-1].split(";"):
                if arg and (not arg.isdigit() or len(arg) > 3):
                    continue
                code = int(arg or 0)
                if code == 0:
                    fg, bg, bold, underline = INK, None, False, False
                elif 30 <= code <= 37:
                    fg = COLORS[code - 30]
                elif 40 <= code <= 47:
                    bg = code - 40
                elif code in (1, 22):
                    bold = code == 1
                elif code in (4, 24):
                    underline = code == 4
                elif code == 2:
                    fg = "#a89984"


def render(report: str) -> str:
    report = re.sub(r"[\x00-\x09\x0b-\x1a\x1c-\x1f\ud800-\udfff\u200b\ufffe\uffff]", "", report)
    lines = report.strip("\n").split("\n")
    plain = [CSI.sub("", line) for line in lines]
    width = int(max(80, max(map(columns, plain))) * CELL + 2 * PAD)
    y = 12
    body = []
    for line, label in zip(lines, plain):
        if re.fullmatch(r"[#=]{4,}", label):
            y += 14
            body.append(f'<path d="M{PAD} {y}.5 H{width-PAD}" stroke="#504945"/>')
            continue
        heading = HEADING.match(label)
        y += STEP + (16 if heading else 0)
        x = PAD
        for text, fg, bg, bold, underline in spans(line):
            length = columns(text) * CELL
            if bg is not None:
                body.append(f'<rect x="{x}" y="{y-25}" width="{length}" height="33" rx="3" fill="{BADGES[bg]}"/>')
                fg = COLORS[bg] if bg in (1, 2, 3) else INK
            if heading:
                fg = "#83a598"
                if x == PAD:
                    body.append(f'<rect x="10" y="{y-19}" width="4" height="20" fill="#fe8019"/>')
            attrs = ' font-weight="700"' if bold or heading else ''
            if underline:
                attrs += ' text-decoration="underline"'
            # Position each padded field independently of fallback font metrics.
            offset = 0
            left = x
            for word in re.finditer(r"\S+(?: \S+)*", text):
                left += columns(text[offset:word.start()]) * CELL
                offset = word.start()
                body.append(f'<text x="{left}" y="{y}" fill="{fg}"{attrs}>{escape(word.group())}</text>')
            x += length
    height = y + 30
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<title>IPQuality · https://github.com/xykt/IPQuality</title>',
        f'<rect x=".5" y=".5" width="{width-1}" height="{height-1}" fill="#282828" stroke="#504945"/>',
        f'<g font-family="{escape(FONT)}" font-size="24">', *body, '</g></svg>'
    ])
