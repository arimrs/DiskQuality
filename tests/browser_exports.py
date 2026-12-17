"""Offline export checks. Requires Playwright and a local Chrome installation."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright


def main():
    report = {
        "topology": {"masked_ip": "192.0.2.17", "cpu_model": "CPU|A\n```</script>"},
        "selected": {"prod": False, "meta": False},
        "matrix": [{"name": "SEQ1M_R_Q32", "r_iops": 42, "r_bw_mbs": 42}, {"name": "bad", "error": True}],
        "production": [{"name": "SKIPPED", "w_iops": 5}],
        "metadata": {"files": 99999},
        "network": {"hubs": [{"hub": "Offline", "avg": -1, "min": -1, "max": -1, "loss": 100}]},
        "sustained": {"timeline": [{"min": 1, "w_mb": 0, "is_seq": True, "sample_seconds": 25}]},
        "ip_quality": {"probes": [{"service": "Test", "state": "restricted", "code": 200}]},
    }
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        source = Path(temp) / "report.json"
        source.write_text(json.dumps(report), encoding="utf-8")
        page_path = source.with_suffix(".html")
        page_path.write_bytes(subprocess.check_output([sys.executable, "server.py", "--render-report", source],
                                                       cwd=Path(__file__).resolve().parents[1]))
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True, reduced_motion="reduce")
        page.set_default_timeout(12000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.saved=t}})")
        page.goto(page_path.as_uri())
        page.locator(".dq-open").click()
        for width in [1280, 390, 320]:
            page.set_viewport_size({"width": width, "height": 800})
            box = page.locator("#dq-choices").bounding_box()
            assert 0 <= box["x"] <= width - box["width"]
        for key in ["text", "nodeseek", "markdown"]:
            buttons = page.locator(f"[data-format={key}] button")
            buttons.first.click()
            value = page.evaluate("window.saved")
            assert "192.0.2.17" not in value and "192.0." in value
            assert "SKIPPED" not in value and "99,999" not in value
            assert "-1.0" not in value and "0.5/1" in value and "bad" in value
            assert "25s" in value and "P95" in value
            assert "\x1b[" not in value
            assert ("::: tab-item" in value) == (key == "nodeseek")
            assert ("| --- |" in value) == (key != "text")
            assert "```" not in value
            with page.expect_download() as save:
                buttons.last.click()
            assert save.value.path().read_bytes() == value.encode()
        page.evaluate("navigator.clipboard.writeText=async()=>{throw Error()};document.execCommand=()=>false")
        page.locator(".dq-choice button").first.click()
        assert page.evaluate("document.activeElement.selectionEnd > 0")
        page.keyboard.press("Escape")
        assert not page.locator("#dq-choices").is_visible()
        page.locator(".dq-open").click()
        page.locator(".dq-see").click()
        page.evaluate('document.querySelector("#dq-image").decode()')
        with page.expect_download() as save:
            page.locator("#dq-png").click()
        assert save.value.path().read_bytes().startswith(b"\x89PNG")
        with page.expect_download() as save:
            page.locator("#dq-gallery [data-html]").click()
        saved = Path(temp) / "snapshot.html"
        save.value.save_as(saved)
        page.goto(saved.as_uri())
        assert page.locator(".dq-open").is_visible()
        public = "https://report.example/r/demo-123"
        ext = "png" if '"pngCards":' in page_path.read_text(encoding="utf-8") else "svg"
        page.route(public, lambda route: route.fulfill(path=page_path))
        page.goto(public)
        page.locator(".dq-open").click()
        for key in ["nodeseek", "markdown"]:
            page.locator(f"[data-format={key}] button").first.click()
            value = page.evaluate("window.saved")
            assert public + "/glass-overview." + ext in value
            assert "glass-fio." + ext in value and "glass-device." + ext in value
            assert "ansi" not in value and "SKIPPED" not in value
            assert ("::: tab-item" in value) == (key == "nodeseek")
        assert not errors, errors
        browser.close()
        print("Offline browser export checks passed.")


if __name__ == "__main__":
    main()
