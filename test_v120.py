"""Offline v1.2 regressions. All uploads stay in an isolated localhost directory."""
import http.client
import json
import os
import re
import subprocess
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import disk_bench_core as core
import server


class Unlock(unittest.TestCase):
    def test_scoring(self):
        for passed in range(15):
            for limited in range(15 - passed):
                states = ["pass"] * passed + ["restricted"] * limited + ["denied"] * (14 - passed - limited)
                score = core.unlock_score([dict(state=s) for s in states])
                points = passed + limited / 2
                self.assertEqual(score["unlock_points"], points)
                self.assertEqual(score["unlock_score_14"], points)
                self.assertEqual(score["unlock_total"], 14)
                self.assertEqual(score["unlock_score_display"], f"{points:.1f}/14")
                self.assertEqual(score["unlock_pct"], round(points / 14 * 100, 1))
                self.assertEqual(score["denied_count"], states.count("denied"))
        self.assertEqual(core.unlock_score([dict(ok=True)] + [dict(ok=False)] * 15)["unlock_pct"], 6.3)

    def test_markers(self):
        ok = (200, "ok")
        cases = [
            ("TikTok", "pass", (200, '"region":"DE"')),
            ("Disney+", "pass", (200, '{"assertion":"abc"}'), (200, '{"refresh_token":"t"}'),
             (200, '{"extensions":{"sdk":{"session":{"location":{"countryCode":"DE"},"inSupportedLocation":true}}}}'), ok),
            ("Netflix", "restricted", (200, "Oh no!"), (200, "Oh no!")),
            ("YouTube", "pass", (200, 'ad-free "contentRegion":"DE"')),
            ("AmazonPV", "pass", (200, '"currentTerritory": "DE"')),
            ("Reddit", "restricted", (403, 'country="DE"'), ok),
            ("ChatGPT", "restricted", ok, (403, "VPN"), (200, "loc=DE")),
            ("ChatGPT", "restricted", (403, "unsupported_country"), ok, (403, ""), ok),
            ("Spotify", "restricted", (200, '{"status":320}'), ok),
            ("Spotify", "pass", (200, '{"status":311}')),
            ("Quora", "restricted", (503, "cf-mitigated: challenge")),
            ("Claude", "denied", (200, "loc=HK"), (405, "")),
            ("Gemini", "denied", (200, "not available in your country")),
            ("Max", "denied", (200, "Max is not available")),
            ("DAZN", "restricted", (403, ""), ok),
            ("DAZN", "denied", (403, '{"isAllowed":false}')),
            ("Twitch", "pass", (200, 'window.__twilight clientId="aa"'), (200, '{"data":{"requestInfo":{"countryCode":"DE"}}}')),
        ]
        for name, state, *responses in cases:
            with self.subTest(service=name), patch.object(core, "_media_fetch",
                    side_effect=[(*response, "https://example.org/") for response in responses]) as mock:
                p = core._platform_probe(name, dict(core.UNLOCK_PROBES)[name], "-4")
                self.assertEqual(p["state"], state)
                self.assertEqual(len({call.args[2] for call in mock.call_args_list}), 1)
        with patch.object(core, "_media_fetch", return_value=(0, "", "")):
            for name, url in core.UNLOCK_PROBES:
                self.assertEqual(core._platform_probe(name, url, "-4")["state"], "denied")

    def test_privacy(self):
        for addr in ["192.0.2.43", "2001:db8:0:1:2:3:4:5", "::ffff:192.0.2.43", "2001:db8::14"]:
            with self.subTest(addr=addr):
                report = core.public_report(dict(topology=dict(masked_ip=addr, os=addr), env={"PATH": "secret"}))
                self.assertNotIn(addr, json.dumps(report))
                self.assertNotIn("secret", json.dumps(report))
                self.assertEqual(report, core.public_report(report))

    def test_render(self):
        for n in (10, 14):
            rows = [dict(service=name, state="pass") for name, _ in core.UNLOCK_PROBES[:n]]
            if n == 10:
                rows[0] = dict(service="Cloudflare", ok=True)
            data = dict(topology={}, ip_quality=dict(probes=rows))
            for render in (core.render_p2_ansi, core.render_visual_card_svg):
                result = render(data)
                self.assertIn(f"{n}.0/{n}", result)
                for row in rows:
                    self.assertIn(row["service"], result)


class Measurement(unittest.TestCase):
    def test_iostat_tail(self):
        source = "Device r/s rMB/s w/s wMB/s w_await %util\n"
        for rate in [500] * 12 + [400] * 24 + [1.53]:
            source += f"sda 0 0 100 {rate} 4 100\n"
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "stat.log"
            path.write_text(source)
            rows = core.parse_iostat_minutes(path, "sda", 3, duration=180)
            self.assertEqual([x["w_mb"] for x in rows], [500, 400, 400])
            self.assertEqual(core._endurance_summary(rows)["retention_pct"], 80)
            partial = core.parse_iostat_minutes(path, "sda", 4, duration=185)
            self.assertEqual(partial[-1]["sample_seconds"], 5)
            self.assertEqual(core._endurance_summary(rows), core._endurance_summary(partial))

    def test_legacy_iostat_and_weighted_latency(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "stat.log"
            path.write_text("Device: w/s wkB/s await %util\nvda1 1 1024 20 20\nvda1 9 3072 10 40\n")
            rows = core.parse_iostat_minutes(path, "vda", 0, "/dev/vda1", 10)
            self.assertEqual(rows[0]["w_mb"], 2)
            self.assertEqual(rows[0]["w_await"], 11)
            self.assertFalse(rows[0]["is_seq"])

    def test_diskstats_crossing_cutoff(self):
        samples = [(0, 58, (0, 0, 58, 2048 * 58, 116, 0)),
                   (58, 63, (0, 0, 5, 2048 * 5, 10, 0))]
        rows = core._diskstats_minutes(samples, True, 60)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["w_mb"], 1)
        self.assertEqual(rows[0]["w_await"], 2)
        self.assertIsNone(core._endurance_summary(rows)["retention_pct"])
        short = core._diskstats_minutes(samples, True, 8)
        self.assertEqual(short[0]["sample_seconds"], 8)
        self.assertIsNone(core._endurance_summary(short)["steady_w_mb"])
        mixed = dict(rows[0], is_seq=False, w_mb=999)
        self.assertIsNone(core._endurance_summary([*rows, mixed])["retention_pct"])
        self.assertEqual(core._endurance_summary([*rows, dict(rows[0], w_mb=0)])["retention_pct"], 0)

    def test_fio_units_and_missing_percentiles(self):
        stats = {"read": {"bw_bytes": 1048576, "iops": 1, "clat_ns": {"percentile": {"95.000000": 500000}}},
                 "write": {"bw": 2048, "io_kbytes": 7, "iops": 2, "clat_us": {"percentile": {"99": 1500}}}}
        with patch.object(core.shutil, "which", return_value="/usr/bin/fio"), \
             patch.object(core, "run_cmd", return_value=(0, json.dumps({"jobs": [stats]}), "")):
            row = core.run_fio_job("test", "unused", 1, "rw", "1M", 1, 1, 5)
        self.assertEqual((row["r_bw_mbs"], row["w_bw_mbs"], row["w_bytes"]), (1, 2, 7168))
        self.assertEqual((row["r_p95_ms"], row["w_p99_ms"]), (0.5, 1.5))
        self.assertNotIn("r_p99_ms", row)
        self.assertNotIn("w_p95_ms", row)

    def test_average_latency(self):
        for unit in ["3000 us", "3000 µs", "3 ms", "0.003 s"]:
            value = {"direct_seek": f"1 us / {unit} / 20 ms / 1 ms"}
            self.assertEqual(core._seek_average_ms(value), 3)
            score = core.calc_disk_score({}, value, [{"name": "SEQ1M_R_Q32", "r_bw_mbs": 500}],
                                         None, None, None, None)
            self.assertEqual(score["s_lat"], "50")
        self.assertIsNone(core._seek_average_ms({"direct_seek": "N/A"}))

    @unittest.skipUnless(os.name == "posix", "Requires native Bash and Python 3")
    def test_bad_arguments_stop_before_benchmark(self):
        for args in [["--minutes"], ["-m", "nan"], ["-m", "0"], ["-d", "--yes"],
                     ["--gb", "skpi"], ["--lang", "bad"], ["--unknown"], ["-p", "bad"]]:
            with self.subTest(args=args):
                result = subprocess.run(["bash", "run.sh", *args], capture_output=True, timeout=5,
                                        cwd=Path(__file__).parent, env={**os.environ, "TMPDIR": "/nonexistent"})
                self.assertEqual(result.returncode, 2)
                self.assertIn(b"See --help", result.stderr)


class GlassReport(unittest.TestCase):
    def test_optional_compression_falls_back_to_original(self):
        source = b"\x89PNG\r\n\x1a\n" + bytes(60)
        with patch.object(server, "_PNG_OPT", "pngquant"), patch.object(server.subprocess, "run") as run:
            run.return_value.stdout = b"invalid"
            self.assertEqual(server._compact_png(source, 128), source)
            run.return_value.stdout = source[:46]
            self.assertEqual(server._compact_png(source, 128), source[:46])
            run.side_effect = subprocess.TimeoutExpired("pngquant", 5)
            self.assertEqual(server._compact_png(source, 128), source)

    def test_self_contained_snapshot(self):
        source = {
            "lang": "en", "disk_score": None,
            "topology": {"masked_ip": "192.0.2.31", "hostname": "privatehost",
                         "cpu_model": "</script><script>window.bad=1</script>"},
            "selected": {"network": False},
            "plan": {"sustained_seq_sec": 60},
            "sustained": {"timeline": [{"min": 1, "w_mb": 0}, {"min": 2, "w_mb": 180.5}]},
        }
        page = server.render_glass_html(source)
        self.assertIn('<html lang="zh-CN">', page)
        self.assertIn('id="dqr-studio"', page)
        for choice in ["text", "nodeseek", "markdown"]:
            self.assertIn(f'data-format="{choice}"', page)
        self.assertIn('data:font/woff2;base64,', page)
        for value in ("privatehost", "192.0.2.31", "<script>window.bad", "report.json", "fetch(", "setInterval("):
            self.assertNotIn(value, page)
        raw = page.split('<script id="payload" type="application/json">')[1].split('</script>')[0]
        payload = json.loads(raw)
        self.assertEqual(payload["data"]["topology"]["masked_ip"], "192.0.*.*")
        self.assertIsNone(payload["data"]["disk_score"])
        self.assertEqual(payload["phases"], [True, False])
        self.assertEqual(payload["data"]["sustained"]["timeline"][0]["w_mb"], 0)

    def test_invalid_input(self):
        for invalid in [{}, {"topology": None}, {"topology": {}, "elapsed_min": float("nan")}]:
            with self.assertRaises(ValueError):
                server.render_glass_html(invalid)

    def test_public_png_location_is_operator_only(self):
        source = {"topology": {}, "publicCards": "https://ignored.example"}
        page = server.render_glass_html(source, public_cards="https://cards.example/report1/")
        raw = page.split('<script id="payload" type="application/json">')[1].split('</script>')[0]
        self.assertEqual(json.loads(raw)["publicCards"], "https://cards.example/report1")
        self.assertNotIn("ignored.example", page)
        with self.assertRaises(ValueError):
            server.render_glass_html(source, public_cards="https://cards.example/)bad")

    def test_pictures_are_sanitized_and_selected(self):
        source = {"topology": {"masked_ip": "192.0.2.31", "cpu_model": "A</text><script>B"},
                  "network": {"hubs": [{"hub": "SKIPPED"}]}, "selected": {"network": False},
                  "sustained": {"timeline": [{"min": 1, "w_mb": 0.0, "sample_seconds": 25}]}}
        page = server.render_glass_html(source)
        raw = page.split('<script id="payload" type="application/json">')[1].split('</script>')[0]
        pictures = {item["key"]: item["svg"] for item in json.loads(raw)["pictures"]}
        self.assertEqual(set(pictures), {"overview", "device", "sustained"})
        self.assertIn("25s", pictures["sustained"])
        for svg in pictures.values():
            self.assertNotIn("192.0.2.31", svg)
            self.assertNotIn("SKIPPED", svg)
            self.assertFalse(ET.fromstring(svg).findall(".//{*}script"))


class LocalAPI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "ip").mkdir()
        settings = patch.multiple(server, DATA_DIR=str(self.root), IP_DATA_DIR=str(self.root / "ip"),
                                  _RATE_MAP={}, STATS_FILE=str(self.root / "stats"))
        settings.start()
        self.addCleanup(settings.stop)
        env = patch.dict(os.environ, DQ_TRUST_LOOPBACK_PROXY="0")
        env.start()
        self.addCleanup(env.stop)
        self.http = server.ReportServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.http.serve_forever, args=(.02,), daemon=True).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)

    def request(self, path, status, body=None, **headers):
        conn = http.client.HTTPConnection(*self.http.server_address, timeout=5)
        try:
            conn.request("GET" if body is None else "POST", path, body, headers)
            response = conn.getresponse()
            raw = response.read().decode()
            self.assertEqual(response.status, status, raw[:90])
            self.assertNotIn("Traceback", raw)
            if status == 200 and path.startswith(("/r/", "/ip/")):
                for key in ("Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy"):
                    self.assertTrue(response.getheader(key))
                if path.endswith(".svg"):
                    root = ET.fromstring(raw)
                    self.assertFalse(root.findall(".//{*}script"))
                    self.assertFalse(any(k.startswith("on") for e in root.iter() for k in e.attrib))
                else:
                    nonce = re.search('script nonce="([^"]+)"', raw)[1]
                    self.assertIn("'nonce-" + nonce + "'", response.getheader("Content-Security-Policy"))
            return raw
        finally:
            conn.close()

    def test_rate(self):
        for i in range(6):
            path, raw = ("/api/ip/upload", b"report") if i % 2 else ("/api/upload", b'{"topology":{}}')
            self.request(path, 200 if i < 5 else 429, raw, **{"X-Real-IP": f"192.0.2.{i}"})
        server._RATE_MAP["127.0.0.1"][0] -= 61
        self.request("/api/v1/record", 200, b'{"topology":{}}')

    def test_caps(self):
        for path, cap in [("/api/upload", server.MAX_BODY_BYTES), ("/api/ip/upload", server.MAX_IP_BYTES)]:
            self.request(path, 413, b"x", **{"Content-Length": str(cap + 1)})
        for raw in [b'{"topology":{},"x":' + b'[' * 16 + b'0' + b']' * 16 + b'}',
                    b'{"topology":{},"ip_quality":{"probes":[{}]}}', b'{"topology":{},"elapsed_min":NaN}']:
            self.request("/api/upload", 400, raw)

    def test_storage(self):
        raw = b'{"topology":{}}'
        with patch.object(server.os, "link", side_effect=OSError):
            self.request("/api/upload", 507, raw)
        self.assertEqual(list(self.root.iterdir()), [self.root / "ip"])
        with patch.object(server, "STORE_LIMIT", 1):
            rid = json.loads(self.request("/api/upload", 200, raw))["id"]
            self.request("/api/upload", 507, raw)
            self.assertEqual((self.root / (rid + ".json")).stat().st_mode & 0o777, 0o600)
        (self.root / "ip").rmdir()
        (self.root / "ip").symlink_to(self.root.resolve())
        self.request("/api/ip/upload", 507, b"report")

    def test_capacity_guards(self):
        from types import SimpleNamespace
        info = SimpleNamespace(f_blocks=20_000_000, f_bavail=5 * 1024**3 // 4096,
                               f_frsize=4096, f_files=100000, f_favail=99000)
        with patch.object(server.os, "fstatvfs", return_value=info):
            self.request("/api/upload", 507, b'{"topology":{}}')
            info.f_bavail += 1000
            info.f_favail = 5000
            self.request("/api/ip/upload", 507, b"report")
            info.f_favail += 1
            self.request("/api/upload", 200, b'{"topology":{}}')

    def test_constant_time_upload(self):
        with patch.object(server, "STORE_LIMIT", 0):
            (self.root / "legacy.json").write_text('{"topology":{}}')
            self.assertEqual(json.loads(self.request("/healthz", 200))["reports"], 1)
            with patch.object(server.os, "scandir", side_effect=AssertionError("unexpected scan")):
                self.request("/api/upload", 200, b'{"topology":{}}')
                self.request("/api/ip/upload", 200, b"report")
                self.assertEqual(json.loads(self.request("/healthz", 200))["reports"], 2)
            with patch.dict(server._COUNTS, clear=True):
                self.assertEqual(json.loads(self.request("/healthz", 200))["reports"], 2)

    def test_proxy_mode(self):
        with patch.dict(os.environ, DQ_TRUST_LOOPBACK_PROXY="1"):
            for i in range(6):
                self.request("/api/upload", 200, b'{"topology":{}}', **{"X-Real-IP": f"192.0.2.{i}"})
        self.assertEqual(len(server._RATE_MAP), 6)

    def test_paths(self):
        for path in ("/r/../abc", "/r/%2e%2e%2fabc", "/ip/../abc.svg", "/r/" + "a" * 100):
            self.request(path, 404)
        for directory, suffix, url, code in [(self.root, ".json", "/r/abcdef", 410),
                                              (self.root / "ip", ".ansi", "/ip/abcdef.svg", 404)]:
            (directory / ("abcdef" + suffix)).symlink_to(Path(__file__).resolve())
            self.request(url, code)

    def test_private(self):
        marker = '</script><script>alert(1)</script><svg onload="bad">'
        d = dict(topology=dict(masked_ip="2001:db8::4631", hostname="privatehost", cpu_model=marker,
                               target_dir="/home/privateuser", disks=[dict(mountpoint="/home/privateuser")]),
                 ip_quality=dict(meta=dict(org="198.51.100.143", env="secret")),
                 geekbench=dict(url="javascript:bad"), version=marker)
        rid = json.loads(self.request("/api/upload", 200, json.dumps(d)))["id"]
        stored = (self.root / (rid + ".json")).read_text()
        self.assertIn("2001:0db8:*:*", stored)
        for text in [stored] + [self.request("/r/" + rid + suffix, 200) for suffix in ("", ".svg", "/card.svg")]:
            for secret in ("privateuser", "privatehost", "::4631", "198.51.100.143", "secret", "javascript:bad"):
                self.assertNotIn(secret, text)
            if text != stored:
                self.assertNotIn("<script>alert", text)
        self.assertEqual(server._mask_ip_str("192.0.2.34"), "192.0.*.*")

    def test_legacy_and_new_records_render_on_read(self):
        raw = json.dumps({"topology": {}, "lang": "en", "_report_ui": "client-value"})
        old = self.root / "oldrecord.json"
        old.write_text(raw, encoding="utf-8")
        for path in ("/api/v1/record", "/api/upload"):
            rid = json.loads(self.request(path, 200, raw))["id"]
            stored = json.loads((self.root / (rid + ".json")).read_text(encoding="utf-8"))
            self.assertNotIn("_report_ui", stored)
            self.assertIn('id="dqr-studio"', self.request("/r/" + rid, 200))
            self.assertIn("<svg", self.request("/r/" + rid + "/card.svg", 200))
        page = self.request("/r/oldrecord", 200)
        self.assertNotIn('id="dashboard"', page)
        self.assertIn('id="dqr-studio"', page)
        for suffix in (".svg", "/card.svg", "/full.svg", "/overview.svg", "/disk.svg",
                       "/endurance.svg", "/meta.svg", "/netip.svg"):
            svg = self.request("/r/oldrecord" + suffix, 200)
            self.assertIn("WenKai", svg)
            self.assertIn("性能概览", svg)
        self.assertEqual(old.read_text(encoding="utf-8"), raw)

    def test_forum_pictures(self):
        payload = {"topology": {"cpu_model": "CPU"}, "matrix": [{"name": "SEQ1M_R_Q32", "r_iops": 42}]}
        rid = json.loads(self.request("/api/v1/record", 200, json.dumps(payload)))["id"]
        for section in ("overview", "fio", "device"):
            svg = self.request(f"/r/{rid}/glass-{section}.svg", 200)
            self.assertIn("data:font/woff2;base64,", svg)
            self.assertIn("DiskQuality", svg)
        self.request(f"/r/{rid}/glass-network.svg", 404)
        self.request("/r/missing-report/glass-overview.svg", 410)

    @unittest.skipUnless(server._PNG_TOOL, "Requires rsvg-convert")
    def test_png_is_anonymous_and_tracks_source(self):
        path = self.root / "olderreport.json"
        url = "/r/olderreport/glass-overview.png"
        def read_png(status):
            conn = http.client.HTTPConnection(*self.http.server_address, timeout=15)
            try:
                conn.request("GET", url, headers={"Referer": "https://www.nodeseek.com/"})
                response = conn.getresponse()
                self.assertEqual(response.status, status)
                if status == 200:
                    self.assertEqual(response.getheader("Content-Type"), "image/png")
                return response.read()
            finally:
                conn.close()
        path.write_text('{"topology":{}}')
        first = read_png(200)
        self.assertTrue(first.startswith(b"\x89PNG"))
        self.assertEqual(first, read_png(200))
        path.write_text('{"topology":{}, "disk_score":{"score":76}}')
        self.assertNotEqual(first, read_png(200))
        path.unlink()
        read_png(410)

    def test_ip(self):
        raw = b'\x1b[32mIP 192.0.2.43 2001:db8::987\x1b[0m\nProxy: No\n<script>alert(2)</script>'
        url = self.request("/api/ip/upload?format=text", 200, raw).strip()
        self.assertRegex(url, r"/ip/[A-Za-z0-9]{10}\.svg$")
        path = url[len(server.SITE_URL):]
        self.request(path[:-4], 302)
        svg = self.request(path, 200)
        self.assertIn("&lt;script&gt;", svg)
        for text in (svg, next((self.root / "ip").glob("*.ansi")).read_text()):
            self.assertNotIn("192.0.2.43", text)
            self.assertNotIn("::987", text)
        for secret in (b"HTTP_PROXY=http://private", b"-----BEGIN OPENSSH PRIVATE KEY-----", b"Traceback (most recent call last)"):
            self.request("/api/ip/upload", 400, secret)


if __name__ == "__main__":
    unittest.main()
