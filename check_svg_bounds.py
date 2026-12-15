"""Run python3 check_svg_bounds.py REPORT.json [IP_QUALITY.json] with librsvg 2.46+."""
import ctypes as c
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import disk_bench_core as core


class Rect(c.Structure):
    _fields_ = [(name, c.c_double) for name in ("x", "y", "w", "h")]


def check(svg):
    lib = c.CDLL("librsvg-2.so.2")
    lib.rsvg_handle_new_from_data.restype = c.c_void_p
    root = ET.fromstring(svg)
    texts = root.findall(".//{*}text")
    for i, element in enumerate(texts):
        element.set("id", f"check{i}")
    raw = ET.tostring(root, encoding="utf-8")
    handle = c.c_void_p(lib.rsvg_handle_new_from_data(raw, c.c_size_t(len(raw)), None))
    assert handle
    view = Rect(*map(float, root.get("viewBox").split()))
    boxes = []
    issues = []
    try:
        for element in texts:
            ink = Rect()
            ident = ("#" + element.get("id")).encode()
            assert lib.rsvg_handle_get_geometry_for_layer(handle, ident, c.byref(view), c.byref(ink), None, None)
            x, y, right, bottom = ink.x, ink.y, ink.x + ink.w, ink.y + ink.h
            if min(x, y) < 0 or right > view.w or bottom > view.h:
                issues.append(("clipping", element.text))
            for a, b, r, d, label in boxes:
                dx, dy = min(r, right) - max(x, a), min(d, bottom) - max(y, b)
                if dx > 0 and dy > 0:
                    issues.append(("overlap", label, element.text, round(dx, 2), round(dy, 2)))
            boxes.append((x, y, right, bottom, element.text))
    finally:
        lib.g_object_unref(handle)
    print(len(boxes), "text elements,", len(issues), "issues", issues[:6])
    assert boxes
    return len(issues)


if __name__ == "__main__":
    report = json.loads(Path(sys.argv[1]).read_text())
    errors = 0
    for extra in [None, *sys.argv[2:]]:
        if extra:
            report["ip_quality"].update(json.loads(Path(extra).read_text()))
            report["version"] = core.VERSION
        for lang in ("zh", "en"):
            for svg in (core.render_visual_card_svg(report, lang),
                        core.render_ansi_to_svg_str(core.render_p2_ansi(report, lang))):
                records = report["ip_quality"]["probes"]
                assert all(row["service"] in svg for row in records)
                assert core.unlock_score(records)["unlock_score_display"] in svg
                print(len(records), lang, end=" ")
                errors += check(svg)
    sys.exit(bool(errors))
