"""Offline v1.2 regressions. All uploads stay in an isolated localhost directory."""
import http.client
import json
import os
import re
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
