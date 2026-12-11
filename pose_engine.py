"""Run the bundled Pose Landmarker on a photo.

Detection happens on the party computer. Player phones never receive
landmarks or scores from this module; the HTTP server only hands those to
the signed-in host.
"""

from __future__ import annotations

import contextlib
import os

# Quiet native logs before MediaPipe loads.
os.environ.setdefault("GLOG_minloglevel", "2")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("ABSL_MIN_LOG_LEVEL", "2")

from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
except Exception:
    pillow_heif = None

import mediapipe as mp
from mediapipe.tasks.python.core.base_options import BaseOptions
from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions

MAX_EDGE = 1400


@contextlib.contextmanager
def _quiet_native_logs():
    """MediaPipe writes a burst of C++ logs while the model loads."""
    devnull = os.open(os.devnull, os.O_WRONLY)
    saved = os.dup(2)
    os.dup2(devnull, 2)
    try:
        yield
    finally:
        os.dup2(saved, 2)
        os.close(saved)
        os.close(devnull)


class PoseEngine:
    def __init__(self, model_path: str | Path):
        path = str(model_path)
        if not Path(path).is_file():
            raise FileNotFoundError(f"Pose model not found: {path}")
        options = PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=path),
            num_poses=1,
            min_pose_detection_confidence=0.35,
            min_pose_presence_confidence=0.35,
        )
        with _quiet_native_logs():
            self._landmarker = PoseLandmarker.create_from_options(options)

    def detect(self, image: Image.Image) -> list[list[float]] | None:
        rgb = np.ascontiguousarray(image.convert("RGB"))
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect(mp_image)
        if not result.pose_landmarks:
            return None
        pose = result.pose_landmarks[0]
        landmarks = []
        for lm in pose:
            vis = lm.visibility
            if vis is None:
                vis = lm.presence if lm.presence is not None else 0.0
            landmarks.append([round(float(lm.x), 5), round(float(lm.y), 5), round(float(vis), 4)])
        if len(landmarks) < 33:
            return None
        return landmarks[:33]


def load_photo(raw: bytes) -> Image.Image:
    """Decode a phone photo, apply EXIF rotation, and cap the long edge."""
    if not raw:
        raise ValueError("empty")
    from io import BytesIO

    try:
        image = Image.open(BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("unreadable") from exc
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGB")
    w, h = image.size
    edge = max(w, h)
    if edge > MAX_EDGE:
        scale = MAX_EDGE / edge
        image = image.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
    return image


def jpeg_bytes(image: Image.Image, quality: int = 86) -> bytes:
    from io import BytesIO

    buf = BytesIO()
    image.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()
