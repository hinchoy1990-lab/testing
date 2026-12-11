#!/usr/bin/env python3
"""Party server for the pose-matching game.

Phones on the same Wi-Fi open this computer, send a name and a photo, and
only get back a confirmation. Pose detection and the 1–100 score run here.
The ranking, the scores, and the photos are served only to a host who has
the PIN.

    python3 server.py --pin 888888 --title "Annual Party"

Then open http://THIS-COMPUTER:8080/host on the host laptop, and let
everyone else open the player link (or the QR code on the host page).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from party_store import Store, clean_name, clean_pin, clean_title
from pose_engine import PoseEngine, jpeg_bytes, load_photo
from pose_score import assess, compare_poses

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
MODEL = ROOT / "model" / "pose_landmarker_lite.task"
ENTRY_ID = re.compile(r"^[0-9a-f]{32}$")
MAX_BODY = 12_000_000
# Wrong PIN attempts from one client. A public proxy must key this by the
# forwarded client address, or every guest would share the proxy's IP.
PIN_FAILS = 8
PIN_WINDOW_SECONDS = 60
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}

CSP = (
    "default-src 'self'; "
    "img-src 'self' blob:; "
    "font-src 'self'; "
    "style-src 'self'; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


def lan_ips() -> list[str]:
    found: list[str] = []
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        found.append(sock.getsockname()[0])
        sock.close()
    except OSError:
        pass
    try:
        out = subprocess.check_output(["hostname", "-I"], text=True, timeout=2)
        for ip in out.split():
            if ":" not in ip and not ip.startswith("127."):
                found.append(ip)
    except (OSError, subprocess.SubprocessError):
        pass
    unique = []
    for ip in found:
        if ip not in unique and not ip.startswith("127."):
            unique.append(ip)
    return unique


def header_first(value: str | None) -> str:
    if not value:
        return ""
    return value.split(",")[0].strip().strip('"')


def forwarded_https(value: str | None) -> bool:
    return header_first(value).lower() == "https"


def hostname_only(host: str) -> str:
    host = (host or "").strip()
    if not host:
        return ""
    if host.startswith("["):
        end = host.find("]")
        return host[1:end] if end != -1 else host
    if host.count(":") == 1:
        return host.split(":", 1)[0]
    return host


def client_key(forwarded_for: str | None, remote: str) -> str:
    """Identity for the PIN limit.

    When a reverse proxy sends X-Forwarded-For, the first address is the
    client (Render sets it that way). Otherwise use the socket address, which
    is the laptop case.
    """
    forwarded = header_first(forwarded_for)
    return forwarded or (remote or "")


def player_link(
    host_header: str | None,
    forwarded_proto: str | None,
    forwarded_host: str | None,
    server_port: int,
    lan_urls: list[str],
) -> dict:
    """Address encoded in the QR code.

    A public name, or any proxied request, is used as-is and is never replaced
    with a LAN address. https is taken from X-Forwarded-Proto. Opening
    localhost with no proxy headers still uses the laptop's LAN address.
    """
    forwarded = header_first(forwarded_host)
    request_host = forwarded or (host_header or "").strip()
    hostname = hostname_only(request_host)
    https = forwarded_https(forwarded_proto)
    local = hostname.lower() in LOCAL_HOSTS
    proxied_or_public = bool(forwarded) or https or (bool(hostname) and not local)
    if proxied_or_public and request_host:
        # Public https is on 443. Drop an internal port such as :10000.
        display = hostname if https and hostname and not local else request_host
        scheme = "https" if https else "http"
        return {
            "playerUrl": f"{scheme}://{display}/",
            "lanUrls": lan_urls,
            "openedOnLocalhost": False,
        }
    if lan_urls:
        url = lan_urls[0]
        if not url.endswith("/"):
            url += "/"
        return {"playerUrl": url, "lanUrls": lan_urls, "openedOnLocalhost": True}
    return {
        "playerUrl": f"http://127.0.0.1:{server_port}/",
        "lanUrls": lan_urls,
        "openedOnLocalhost": True,
    }


def qr_png(url: str) -> bytes:
    import qrcode
    from qrcode.constants import ERROR_CORRECT_M
    from io import BytesIO

    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_M, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#2b1218", back_color="#fff6ea").convert("RGB")
    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def b64_bytes(value) -> bytes:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("empty")
    payload = value.split(",", 1)[1] if value.strip().startswith("data:") and "," in value else value
    payload = "".join(payload.split())
    if len(payload) > MAX_BODY:
        raise ValueError("too-big")
    try:
        return base64.b64decode(payload, validate=False)
    except Exception as exc:
        raise ValueError("bad") from exc


class PartyServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, store: Store, engine: PoseEngine):
        super().__init__(address, Handler)
        self.store = store
        self.engine = engine
        self.lock = threading.Lock()
        self.sessions: set[str] = set()
        self.failures: dict[str, list[float]] = {}


class Handler(BaseHTTPRequestHandler):
    server_version = "PoseParty"
    protocol_version = "HTTP/1.0"

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s  %s\n" % (self.log_date_time_string(), fmt % args))

    @property
    def party(self) -> PartyServer:
        return self.server  # type: ignore[return-value]

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/public":
            self._public_state()
            return
        if path == "/api/host/session":
            self._host_session()
            return
        if path == "/api/host/state":
            if not self._require_host():
                return
            self._host_state()
            return
        if path == "/api/host/qr.png":
            if not self._require_host():
                return
            self._qr()
            return
        if path == "/reference.jpg":
            self._reference_image()
            return
        media = re.fullmatch(r"/media/e/([0-9a-f]{32})\.jpg", path)
        if media:
            if not self._require_host():
                return
            self._entry_image(media.group(1))
            return
        if path in ("/host", "/host/"):
            self._file(STATIC / "host.html")
            return
        if path in ("/", "/index.html"):
            self._file(STATIC / "index.html")
            return
        self._static(path)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/entries":
            self._submit()
            return
        routes = {
            "/api/host/setup": self._setup,
            "/api/host/login": self._login,
            "/api/host/logout": self._logout,
            "/api/host/title": self._set_title,
            "/api/host/pin": self._set_pin,
            "/api/host/reference": self._set_reference,
            "/api/host/reset": self._reset,
            "/api/host/entries/delete": self._delete_entry,
        }
        handler = routes.get(path)
        if handler is None:
            self._json({"error": "not_found"}, 404)
            return
        if path not in ("/api/host/setup", "/api/host/login") and not self._require_host():
            return
        if self.headers.get("X-Pose-Host") != "1":
            self._json({"error": "unauthorised"}, 401)
            return
        handler()

    def _client_ip(self) -> str:
        return client_key(self.headers.get("X-Forwarded-For"), self.client_address[0])

    def _locked_out(self) -> bool:
        now = time.time()
        recent = [t for t in self.party.failures.get(self._client_ip(), []) if now - t < PIN_WINDOW_SECONDS]
        self.party.failures[self._client_ip()] = recent
        return len(recent) >= PIN_FAILS

    def _note_failure(self) -> None:
        self.party.failures.setdefault(self._client_ip(), []).append(time.time())

    def _clear_failures(self) -> None:
        self.party.failures.pop(self._client_ip(), None)

    def _session_token(self) -> str | None:
        raw = self.headers.get("Cookie", "")
        for part in raw.split(";"):
            name, _, value = part.strip().partition("=")
            if name == "pose_host" and value:
                return value
        return None

    def _authed(self) -> bool:
        token = self._session_token()
        return bool(token and token in self.party.sessions)

    def _require_host(self) -> bool:
        if self._authed():
            return True
        self._json({"error": "unauthorised"}, 401)
        return False

    def _set_session(self, token: str) -> None:
        self.send_header("Set-Cookie", self._cookie(token))

    def _clear_session_cookie(self) -> None:
        self.send_header("Set-Cookie", "pose_host=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0")

    def _read_json(self) -> dict | None:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0 or length > MAX_BODY:
            self._json({"ok": False, "error": "bad_image"}, 400)
            return None
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._json({"ok": False, "error": "bad_image"}, 400)
            return None
        if not isinstance(data, dict):
            self._json({"ok": False, "error": "bad_image"}, 400)
            return None
        return data

    def _json(self, payload: dict, status: int = 200, extra_headers=None) -> None:
        body = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        self.send_response(status)
        self._common_headers("application/json; charset=utf-8", len(body))
        if extra_headers:
            for key, value in extra_headers:
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _bytes(self, content: bytes, content_type: str, status: int = 200, extra_headers=None) -> None:
        self.send_response(status)
        self._common_headers(content_type, len(content))
        if extra_headers:
            for key, value in extra_headers:
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(content)

    def _common_headers(self, content_type: str, length: int) -> None:
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        cache = "no-store"
        if content_type.startswith("image/") or content_type.startswith("font/"):
            cache = "private, max-age=86400"
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Connection", "close")

    def _file(self, path: Path) -> None:
        if not path.is_file():
            self._json({"error": "not_found"}, 404)
            return
        data = path.read_bytes()
        kind = CONTENT_TYPES.get(path.suffix.lower(), "application/octet-stream")
        self._bytes(data, kind)

    def _static(self, url_path: str) -> None:
        rel = url_path.lstrip("/")
        if not rel or ".." in rel.split("/"):
            self._json({"error": "not_found"}, 404)
            return
        candidate = (STATIC / rel).resolve()
        static_root = STATIC.resolve()
        if candidate != static_root and static_root not in candidate.parents:
            self._json({"error": "not_found"}, 404)
            return
        if not candidate.is_file():
            self._json({"error": "not_found"}, 404)
            return
        self._file(candidate)

    def _public_state(self) -> None:
        with self.party.lock:
            store = self.party.store
            ready = store.reference is not None
            version = store.reference_version()
            title = store.title
        self._json(
            {
                "title": title,
                "referenceReady": ready,
                "referenceUrl": f"/reference.jpg?v={version}" if ready else None,
            }
        )

    def _host_session(self) -> None:
        with self.party.lock:
            ready = self.party.store.ready
        self._json({"setupRequired": not ready, "authenticated": self._authed()})

    def _host_state(self) -> None:
        with self.party.lock:
            payload = host_payload(self.party.store, self._join_info())
        self._json(payload)

    def _join_info(self) -> dict:
        port = self.party.server_address[1]
        lan_urls = [f"http://{ip}:{port}/" for ip in lan_ips()]
        return player_link(
            self.headers.get("Host"),
            self.headers.get("X-Forwarded-Proto"),
            self.headers.get("X-Forwarded-Host"),
            port,
            lan_urls,
        )

    def _reference_image(self) -> None:
        with self.party.lock:
            blob = self.party.store.reference_jpeg()
        if blob is None:
            self._json({"error": "not_found"}, 404)
            return
        self._bytes(blob, "image/jpeg")

    def _entry_image(self, entry_id: str) -> None:
        with self.party.lock:
            blob = self.party.store.entry_jpeg(entry_id)
        if blob is None:
            self._json({"error": "not_found"}, 404)
            return
        self._bytes(blob, "image/jpeg")

    def _qr(self) -> None:
        info = self._join_info()
        try:
            png = qr_png(info["playerUrl"])
        except ImportError:
            self._json({"error": "qr_unavailable"}, 500)
            return
        self._bytes(png, "image/png")

    def _setup(self) -> None:
        data = self._read_json()
        if data is None:
            return
        pin = clean_pin(data.get("pin"))
        title = clean_title(data.get("title") or "Annual Party Pose Match")
        if pin is None or title is None:
            self._json({"ok": False, "error": "invalid"}, 400)
            return
        with self.party.lock:
            if self.party.store.ready:
                self._json({"ok": False, "error": "already_setup"}, 409)
                return
            self.party.store.create_host(pin, title)
            token = secrets.token_urlsafe(32)
            self.party.sessions.add(token)
        self._json({"ok": True}, extra_headers=[("Set-Cookie", self._cookie(token))])

    def _login(self) -> None:
        if self._locked_out():
            self._json({"ok": False, "error": "locked"}, 429)
            return
        data = self._read_json()
        if data is None:
            return
        pin = data.get("pin")
        with self.party.lock:
            if not self.party.store.ready:
                self._json({"ok": False, "error": "setup_required"}, 409)
                return
            ok = self.party.store.check_pin(pin if isinstance(pin, str) else "")
            token = secrets.token_urlsafe(32) if ok else ""
            if ok:
                self.party.sessions.add(token)
        if not ok:
            self._note_failure()
            self._json({"ok": False, "error": "unauthorised"}, 401)
            return
        self._clear_failures()
        self._json({"ok": True}, extra_headers=[("Set-Cookie", self._cookie(token))])

    def _cookie(self, token: str) -> str:
        secure = forwarded_https(self.headers.get("X-Forwarded-Proto"))
        cookie = f"pose_host={token}; HttpOnly; SameSite=Lax; Path=/; Max-Age=43200"
        if secure:
            cookie += "; Secure"
        return cookie

    def _logout(self) -> None:
        if self._read_json() is None:
            return
        token = self._session_token()
        if token:
            self.party.sessions.discard(token)
        self._json({"ok": True}, extra_headers=[("Set-Cookie", "pose_host=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0")])

    def _set_title(self) -> None:
        data = self._read_json()
        if data is None:
            return
        title = clean_title(data.get("title"))
        if title is None:
            self._json({"ok": False, "error": "invalid"}, 400)
            return
        with self.party.lock:
            self.party.store.set_title(title)
        self._json({"ok": True, "title": title})

    def _set_pin(self) -> None:
        data = self._read_json()
        if data is None:
            return
        pin = clean_pin(data.get("pin"))
        if pin is None:
            self._json({"ok": False, "error": "invalid"}, 400)
            return
        with self.party.lock:
            self.party.store.change_pin(pin)
        self._json({"ok": True})

    def _set_reference(self) -> None:
        data = self._read_json()
        if data is None:
            return
        try:
            raw = b64_bytes(data.get("image"))
            image = load_photo(raw)
        except ValueError:
            self._json({"ok": False, "error": "bad_image"}, 400)
            return
        with self.party.lock:
            landmarks = self.party.engine.detect(image)
            gate = assess(landmarks, reference=True)
            if not gate["ok"]:
                self._json({"ok": False, "error": gate["reason"]}, 400)
                return
            removed = self.party.store.clear_entries()
            version = self.party.store.set_reference(jpeg_bytes(image), landmarks)
        self._json({"ok": True, "removed": removed, "referenceUrl": f"/reference.jpg?v={version}"})

    def _reset(self) -> None:
        data = self._read_json()
        if data is None:
            return
        scope = data.get("scope")
        if scope not in ("entries", "all"):
            self._json({"ok": False, "error": "invalid"}, 400)
            return
        with self.party.lock:
            removed = self.party.store.clear_entries()
            if scope == "all":
                self.party.store.clear_reference()
        self._json({"ok": True, "removed": removed})

    def _delete_entry(self) -> None:
        data = self._read_json()
        if data is None:
            return
        entry_id = data.get("id")
        if not isinstance(entry_id, str) or not ENTRY_ID.fullmatch(entry_id):
            self._json({"ok": False, "error": "invalid"}, 400)
            return
        with self.party.lock:
            found = self.party.store.delete_entry(entry_id)
        if not found:
            self._json({"ok": False, "error": "not_found"}, 404)
            return
        self._json({"ok": True})

    def _submit(self) -> None:
        if self.headers.get("X-Pose-Party") != "1":
            self._json({"ok": False, "error": "bad_image"}, 400)
            return
        data = self._read_json()
        if data is None:
            return
        name = clean_name(data.get("name"))
        if name is None:
            self._json({"ok": False, "error": "name"}, 400)
            return
        try:
            raw = b64_bytes(data.get("image"))
            image = load_photo(raw)
        except ValueError:
            self._json({"ok": False, "error": "bad_image"}, 400)
            return
        with self.party.lock:
            if self.party.store.reference is None:
                self._json({"ok": False, "error": "no_reference"}, 400)
                return
            landmarks = self.party.engine.detect(image)
            gate = assess(landmarks, reference=False)
            if not gate["ok"]:
                # Same shape for every rejection. No measurement of the pose.
                self._json({"ok": False, "error": gate["reason"]}, 400)
                return
            result = compare_poses(self.party.store.reference["landmarks"], landmarks)
            if not result["ok"]:
                self._json({"ok": False, "error": result["reason"]}, 400)
                return
            self.party.store.submit(
                name=name,
                score=result["score"],
                mirrored=result["mirrored"],
                landmarks=landmarks,
                closeness=result["closeness"],
                jpeg=jpeg_bytes(image),
                angle_deg=result["angle_deg"],
                pos_mean=result["pos_mean"],
            )
        # Identical body for every accepted photo, closer or not.
        self._json({"ok": True})


def host_payload(store: Store, join: dict) -> dict:
    version = store.reference_version()
    entries = []
    for entry in store.ranked():
        entries.append(
            {
                "id": entry["id"],
                "name": entry["name"],
                "score": entry["score"],
                "mirrored": entry["mirrored"],
                "createdAt": entry["created_at"],
                "photoUrl": f"/media/e/{entry['id']}.jpg",
                "landmarks": entry["landmarks"],
                "closeness": entry["closeness"],
            }
        )
    reference = None
    if store.reference is not None:
        reference = {
            "url": f"/reference.jpg?v={version}",
            "landmarks": store.reference["landmarks"],
        }
    return {
        "title": store.title,
        "reference": reference,
        "entries": entries,
        "playerUrl": join["playerUrl"],
        "lanUrls": join["lanUrls"],
        "openedOnLocalhost": join["openedOnLocalhost"],
    }


def build_server(host: str, port: int, data_dir: Path, pin: str | None, title: str | None) -> PartyServer:
    if not MODEL.is_file():
        raise SystemExit(f"Pose model is missing at {MODEL}")
    store = Store(data_dir)
    if pin:
        cleaned = clean_pin(pin)
        if cleaned is None:
            raise SystemExit("The PIN needs to be 4 to 32 characters.")
        if store.ready:
            print("A host PIN is already saved. Keeping it. Delete the data folder to choose a new one.")
        else:
            store.create_host(cleaned, clean_title(title) or "Annual Party Pose Match")
            print("Host PIN saved. It is not shown again.")
    elif title and store.ready:
        cleaned_title = clean_title(title)
        if cleaned_title:
            store.set_title(cleaned_title)
    print("Loading the pose model…")
    engine = PoseEngine(MODEL)
    print("Pose model ready.")
    return PartyServer((host, port), store, engine)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the pose party on this computer.")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    parser.add_argument("--data", default=os.environ.get("POSE_PARTY_DATA", str(ROOT / "data")))
    parser.add_argument("--pin", default=os.environ.get("POSE_PARTY_PIN"))
    parser.add_argument("--title", default=os.environ.get("POSE_PARTY_TITLE"))
    args = parser.parse_args(argv)
    data_dir = Path(args.data)
    server = build_server(args.host, args.port, data_dir, args.pin, args.title)
    port = server.server_address[1]
    ips = lan_ips() or ["this-computer"]
    print()
    print("Pose Party is running.")
    print("Scores are shown only on the host page, after the PIN.")
    print(f"Data folder: {data_dir.resolve()}")
    print("Without a persistent disk, that folder is wiped on restart or redeploy.")
    print()
    for ip in ips:
        print(f"  On this machine   http://{ip}:{port}/")
        print(f"  Host page         http://{ip}:{port}/host")
    print()
    print("Laptop: phones join the address above, on the same Wi-Fi.")
    print("Public host: open the https address. The QR code uses that name,")
    print("not a LAN IP, when the proxy sets X-Forwarded-Proto.")
    print("Leave this process running until the party is over.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    main()
