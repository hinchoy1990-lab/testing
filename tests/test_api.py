"""The player API must not contain scores, and a matching pose ranks above a different one."""

from __future__ import annotations

import base64
import json
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from io import BytesIO
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from server import PIN_FAILS, build_server, qr_png

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
# warrior.jpg is a warrior II pose (Pexels / Polina Tankilevitch).
# standing.jpg is a casual standing pose (Pexels / Pavel Danilyuk).


def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="pose-party-"))
        cls.server = build_server("127.0.0.1", 0, cls.tmp, None, None)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def _fetch(self, path, payload=None, header=None, extra=None, opener=None):
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if header:
            headers[header] = "1"
        if extra:
            headers.update(extra)
        request = urllib.request.Request(self.base + path, data=data, headers=headers)
        client = opener or self.opener
        try:
            with client.open(request, timeout=60) as response:
                return response.status, response.read(), response.headers
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read(), exc.headers

    def _req(self, path, payload=None, header=None, extra=None, opener=None):
        status, raw, headers = self._fetch(path, payload, header, extra, opener)
        return status, raw.decode("utf-8"), headers

    def test_player_files_do_not_mention_results(self):
        banned = ("score", "leaderboard", "ranking", "percent")
        for name in ("static/index.html", "static/player.js", "static/player.css"):
            text = (ROOT / name).read_text(encoding="utf-8").lower()
            for word in banned:
                self.assertNotIn(word, text, f"{word} leaked into {name}")

    def test_matching_pose_ranks_above_a_different_one_and_players_see_neither(self):
        status, body, _ = self._req("/api/public")
        self.assertEqual(status, 200)
        public = json.loads(body)
        self.assertNotIn("score", body.lower())
        self.assertNotIn("entries", public)
        self.assertNotIn("landmarks", public)

        status, body, _ = self._req("/api/host/state")
        self.assertEqual(status, 401)
        self.assertNotIn("score", body.lower())
        self.assertNotIn("landmarks", body.lower())

        status, body, _ = self._req(
            "/api/host/setup",
            {"pin": "123", "title": "Acme Annual Party"},
            header="X-Pose-Host",
        )
        self.assertEqual(status, 400, body)
        status, body, _ = self._req(
            "/api/host/setup",
            {"pin": "2468", "title": "Acme Annual Party"},
            header="X-Pose-Host",
        )
        self.assertEqual(status, 200, body)
        self.assertEqual(len("2468"), 4)

        status, body, _ = self._req(
            "/api/host/reference",
            {"image": _b64(FIXTURES / "warrior.jpg")},
            header="X-Pose-Host",
        )
        self.assertEqual(status, 200, body)

        status, body, _ = self._req(
            "/api/entries",
            {"name": "Alex", "image": _b64(FIXTURES / "warrior.jpg")},
            header="X-Pose-Party",
        )
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body), {"ok": True})
        self.assertNotIn("score", body.lower())

        status, body, _ = self._req(
            "/api/entries",
            {"name": "Bea", "image": _b64(FIXTURES / "standing.jpg")},
            header="X-Pose-Party",
        )
        self.assertEqual(json.loads(body), {"ok": True})

        # A worse repeat of Alex must not change what the player is told.
        status, body, _ = self._req(
            "/api/entries",
            {"name": "alex", "image": _b64(FIXTURES / "standing.jpg")},
            header="X-Pose-Party",
        )
        self.assertEqual(json.loads(body), {"ok": True})

        red = BytesIO()
        Image.new("RGB", (480, 640), (180, 20, 40)).save(red, format="JPEG")
        status, body, _ = self._req(
            "/api/entries",
            {"name": "No One", "image": base64.b64encode(red.getvalue()).decode("ascii")},
            header="X-Pose-Party",
        )
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(body)["error"], "no_person")
        self.assertNotIn("score", body.lower())

        crop = Image.open(FIXTURES / "warrior.jpg")
        crop = crop.crop((0, 0, crop.width, int(crop.height * 0.42)))
        buf = BytesIO()
        crop.save(buf, format="JPEG")
        status, body, _ = self._req(
            "/api/entries",
            {"name": "Cropped", "image": base64.b64encode(buf.getvalue()).decode("ascii")},
            header="X-Pose-Party",
        )
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(body)["error"], "partial")

        status, body, _ = self._req("/api/public")
        self.assertNotIn("score", body.lower())
        self.assertNotIn("Alex", body)

        guest = urllib.request.build_opener()
        request = urllib.request.Request(self.base + "/api/host/state")
        with self.assertRaises(urllib.error.HTTPError) as caught:
            guest.open(request, timeout=30)
        self.assertEqual(caught.exception.code, 401)
        denied = caught.exception.read().decode("utf-8")
        self.assertNotIn("score", denied.lower())

        status, body, _ = self._req("/api/host/state")
        self.assertEqual(status, 200, body)
        host = json.loads(body)
        by_name = {e["name"]: e for e in host["entries"]}
        self.assertEqual(set(by_name), {"Alex", "Bea"})
        self.assertGreaterEqual(by_name["Alex"]["score"], 97)
        self.assertLessEqual(by_name["Bea"]["score"], 60)
        self.assertGreater(by_name["Alex"]["score"], by_name["Bea"]["score"] + 25)
        self.assertEqual([e["name"] for e in host["entries"]], ["Alex", "Bea"])

        photo_url = by_name["Bea"]["photoUrl"]
        request = urllib.request.Request(self.base + photo_url)
        with self.assertRaises(urllib.error.HTTPError) as caught:
            guest.open(request, timeout=30)
        self.assertEqual(caught.exception.code, 401)

        page = guest.open(self.base + "/", timeout=30).read().decode("utf-8").lower()
        self.assertNotIn("score", page)
        self.assertNotIn("leaderboard", page)

        public_headers = {
            "Host": "party.example.com",
            "X-Forwarded-Proto": "https",
            "X-Forwarded-For": "203.0.113.20",
        }
        status, body, _ = self._req("/api/host/state", extra=public_headers)
        self.assertEqual(status, 200, body)
        hosted = json.loads(body)
        self.assertEqual(hosted["playerUrl"], "https://party.example.com/")
        self.assertFalse(hosted["openedOnLocalhost"])
        self.assertNotIn("score", json.dumps({k: hosted[k] for k in ("playerUrl", "title")}).lower())
        status, png, png_headers = self._fetch("/api/host/qr.png", extra=public_headers)
        self.assertEqual(status, 200)
        self.assertIn("image/png", png_headers.get("Content-Type", ""))
        self.assertEqual(png, qr_png("https://party.example.com/"))
        self.assertNotEqual(png, qr_png("http://10.0.0.5:8080/"))

        status, body, _ = self._req(
            "/api/entries",
            {"name": "Casey", "image": _b64(FIXTURES / "warrior.jpg")},
            header="X-Pose-Party",
            extra=public_headers,
        )
        self.assertEqual(json.loads(body), {"ok": True})
        self.assertNotIn("score", body.lower())

        locked = urllib.request.build_opener()
        forwarded = {"X-Forwarded-For": "203.0.113.50", "X-Pose-Host": "1"}
        for _ in range(PIN_FAILS):
            status, body, _ = self._req(
                "/api/host/login",
                {"pin": "9999"},
                extra=forwarded,
                opener=locked,
            )
            self.assertEqual(status, 401, body)
            self.assertNotIn("score", body.lower())
        status, body, _ = self._req(
            "/api/host/login",
            {"pin": "2468"},
            extra=forwarded,
            opener=locked,
        )
        self.assertEqual(status, 429, body)
        self.assertNotIn("score", body.lower())
        other = urllib.request.build_opener()
        status, body, _ = self._req(
            "/api/host/login",
            {"pin": "9999"},
            extra={"X-Forwarded-For": "203.0.113.77", "X-Pose-Host": "1"},
            opener=other,
        )
        self.assertEqual(status, 401, body)
        status, body, _ = self._req("/api/host/state", opener=other)
        self.assertEqual(status, 401)
        self.assertNotIn("score", body.lower())


if __name__ == "__main__":
    unittest.main()
