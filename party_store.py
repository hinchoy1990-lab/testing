"""Photos and scores saved on the party computer.

Player photos are kept only until the host clears them or replaces the
reference pose. Nothing here is sent to a cloud service.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path

from pose_score import rank_entries


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def clean_name(value) -> str | None:
    if not isinstance(value, str):
        return None
    name = " ".join(value.split())
    if not name or len(name) > 24:
        return None
    if any(ord(ch) < 32 for ch in name):
        return None
    return name


def clean_title(value) -> str | None:
    if not isinstance(value, str):
        return None
    title = " ".join(value.split())
    if not title or len(title) > 48:
        return None
    if any(ord(ch) < 32 for ch in title):
        return None
    return title


def clean_pin(value) -> str | None:
    if not isinstance(value, str):
        return None
    pin = value.strip()
    if len(pin) < 4 or len(pin) > 32:
        return None
    if any(ord(ch) < 32 for ch in pin):
        return None
    return pin


def hash_pin(pin: str, salt: bytes) -> str:
    digest = hashlib.scrypt(pin.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return digest.hex()


class Store:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.entries_dir = self.root / "entries"
        self.entries_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.root / "config.json"
        self.reference_json = self.root / "reference.json"
        self.reference_jpg = self.root / "reference.jpg"
        self.config = _read_json(self.config_path)
        self.entries = self._load_entries()
        self.reference = _read_json(self.reference_json) if self.reference_jpg.is_file() else None

    @property
    def ready(self) -> bool:
        return bool(self.config and self.config.get("pin_hash") and self.config.get("pin_salt"))

    @property
    def title(self) -> str:
        if self.config and self.config.get("title"):
            return self.config["title"]
        return "Annual Party Pose Match"

    def _load_entries(self) -> list[dict]:
        found = []
        for path in self.entries_dir.glob("*.json"):
            data = _read_json(path)
            if not data or "id" not in data:
                continue
            photo = self.entries_dir / f"{data['id']}.jpg"
            if photo.is_file():
                found.append(data)
        return found

    def create_host(self, pin: str, title: str) -> None:
        salt = secrets.token_bytes(16)
        self.config = {
            "pin_salt": salt.hex(),
            "pin_hash": hash_pin(pin, salt),
            "title": title,
            "reference_version": 0,
        }
        _write_json(self.config_path, self.config)

    def check_pin(self, pin: str) -> bool:
        if not self.ready or not isinstance(pin, str):
            return False
        salt = bytes.fromhex(self.config["pin_salt"])
        candidate = hash_pin(pin, salt)
        return hmac.compare_digest(candidate, self.config["pin_hash"])

    def change_pin(self, pin: str) -> None:
        salt = secrets.token_bytes(16)
        self.config["pin_salt"] = salt.hex()
        self.config["pin_hash"] = hash_pin(pin, salt)
        _write_json(self.config_path, self.config)

    def set_title(self, title: str) -> None:
        self.config["title"] = title
        _write_json(self.config_path, self.config)

    def set_reference(self, jpeg: bytes, landmarks: list) -> int:
        self.reference_jpg.write_bytes(jpeg)
        self.reference = {"landmarks": landmarks}
        _write_json(self.reference_json, self.reference)
        version = int(self.config.get("reference_version", 0)) + 1
        self.config["reference_version"] = version
        _write_json(self.config_path, self.config)
        return version

    def clear_reference(self) -> None:
        self.reference = None
        self.reference_jpg.unlink(missing_ok=True)
        self.reference_json.unlink(missing_ok=True)
        if self.config:
            self.config["reference_version"] = int(self.config.get("reference_version", 0)) + 1
            _write_json(self.config_path, self.config)

    def reference_version(self) -> int:
        if not self.config:
            return 0
        return int(self.config.get("reference_version", 0))

    def _delete_files(self, entry_id: str) -> None:
        (self.entries_dir / f"{entry_id}.json").unlink(missing_ok=True)
        (self.entries_dir / f"{entry_id}.jpg").unlink(missing_ok=True)

    def clear_entries(self) -> int:
        count = len(self.entries)
        for entry in self.entries:
            self._delete_files(entry["id"])
        self.entries = []
        return count

    def delete_entry(self, entry_id: str) -> bool:
        kept = []
        found = False
        for entry in self.entries:
            if entry["id"] == entry_id:
                self._delete_files(entry_id)
                found = True
            else:
                kept.append(entry)
        self.entries = kept
        return found

    def submit(
        self,
        *,
        name: str,
        score: int,
        mirrored: bool,
        landmarks: list,
        closeness: dict,
        jpeg: bytes,
        angle_deg: float,
        pos_mean: float,
    ) -> None:
        """Keep one photo per nickname: the closer pose.

        A repeat that is not closer is discarded. Callers must not tell the
        player which of those happened.
        """
        key = name.casefold()
        current = next((e for e in self.entries if e.get("name_key") == key), None)
        if current and int(current["score"]) >= int(score):
            return
        if current:
            self._delete_files(current["id"])
            self.entries = [e for e in self.entries if e["id"] != current["id"]]
        entry_id = secrets.token_hex(16)
        entry = {
            "id": entry_id,
            "name": name,
            "name_key": key,
            "score": int(score),
            "mirrored": bool(mirrored),
            "created_at": _now(),
            "angle_deg": angle_deg,
            "pos_mean": pos_mean,
            "landmarks": landmarks,
            "closeness": closeness,
        }
        (self.entries_dir / f"{entry_id}.jpg").write_bytes(jpeg)
        _write_json(self.entries_dir / f"{entry_id}.json", entry)
        self.entries.append(entry)

    def ranked(self) -> list[dict]:
        return rank_entries(self.entries)

    def entry_jpeg(self, entry_id: str) -> bytes | None:
        path = self.entries_dir / f"{entry_id}.jpg"
        if not path.is_file():
            return None
        return path.read_bytes()

    def reference_jpeg(self) -> bytes | None:
        if not self.reference_jpg.is_file():
            return None
        return self.reference_jpg.read_bytes()
