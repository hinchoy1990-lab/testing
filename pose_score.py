"""Compare two body poses and map the difference to a 1–100 party score.

Landmarks are MediaPipe Pose Landmarker points: 33 of [x, y, visibility]
with x and y in image-normalized coordinates (origin at the top left).

Position in the frame is removed by centering on the hips and dividing by
torso length, so a person standing further left or further from the camera
is not penalized. The pose is not rotated: leaning is part of the pose.
Left-right mirroring is tried, and the closer orientation wins, because
people often copy a photo as if it were a mirror.

The displayed percentage is not the model's confidence. Identical landmarks
score 100. A weighted blend of bone-angle similarity and joint-position
similarity is scaled with an exponential curve (see ANGLE_* and POS_*) so
a close copy stays high and a clearly different pose falls away. The floor
is 1.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

# Tuned against real photos (see tests). Identical landmarks are exactly 100.
# Around 15° mean bone error still lands in the mid-80s; around 50° falls
# toward the 40s; a very different pose sits in the teens or below.
ANGLE_DIV = 62.0
ANGLE_POW = 1.25
POS_DIV = 0.72
POS_POW = 1.15
ANGLE_WEIGHT = 0.64
POS_WEIGHT = 0.36

VIS_OK = 0.55
MIN_TORSO = 0.07
MIN_PLAYER_LIMBS = 4
MIN_REFERENCE_LIMB_BONES = 6
MIN_SHARED_LIMB_BONES = 4

# MediaPipe pose landmark indices.
NOSE = 0
L_SHOULDER, R_SHOULDER = 11, 12
L_ELBOW, R_ELBOW = 13, 14
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_ANKLE, R_ANKLE = 27, 28

TORSO_INDEXES = (L_SHOULDER, R_SHOULDER, L_HIP, R_HIP)
LIMB_JOINTS = (L_ELBOW, R_ELBOW, L_WRIST, R_WRIST, L_KNEE, R_KNEE, L_ANKLE, R_ANKLE)

# (start, end, weight, group). Group "limb" is arms and legs.
BONES: tuple[tuple[int, int, float, str], ...] = (
    (L_SHOULDER, L_ELBOW, 1.5, "limb"),
    (L_ELBOW, L_WRIST, 1.7, "limb"),
    (R_SHOULDER, R_ELBOW, 1.5, "limb"),
    (R_ELBOW, R_WRIST, 1.7, "limb"),
    (L_HIP, L_KNEE, 1.3, "limb"),
    (L_KNEE, L_ANKLE, 1.25, "limb"),
    (R_HIP, R_KNEE, 1.3, "limb"),
    (R_KNEE, R_ANKLE, 1.25, "limb"),
    (L_SHOULDER, L_HIP, 0.8, "torso"),
    (R_SHOULDER, R_HIP, 0.8, "torso"),
    (L_SHOULDER, R_SHOULDER, 0.55, "torso"),
    (L_HIP, R_HIP, 0.4, "torso"),
)

POS_JOINTS: tuple[tuple[int, float], ...] = (
    (NOSE, 0.3),
    (L_SHOULDER, 1.0),
    (R_SHOULDER, 1.0),
    (L_ELBOW, 1.35),
    (R_ELBOW, 1.35),
    (L_WRIST, 1.7),
    (R_WRIST, 1.7),
    (L_HIP, 0.65),
    (R_HIP, 0.65),
    (L_KNEE, 1.25),
    (R_KNEE, 1.25),
    (L_ANKLE, 1.15),
    (R_ANKLE, 1.15),
)

MIRROR_PAIRS = (
    (1, 4),
    (2, 5),
    (3, 6),
    (7, 8),
    (9, 10),
    (11, 12),
    (13, 14),
    (15, 16),
    (17, 18),
    (19, 20),
    (21, 22),
    (23, 24),
    (25, 26),
    (27, 28),
    (29, 30),
    (31, 32),
)


def _vis(point: Sequence[float]) -> float:
    if len(point) < 3 or point[2] is None:
        return 0.0
    return float(point[2])


def _usable(landmarks: Sequence[Sequence[float]], index: int) -> bool:
    if index >= len(landmarks):
        return False
    return _vis(landmarks[index]) >= VIS_OK


def _xy(point: Sequence[float]) -> tuple[float, float]:
    return float(point[0]), float(point[1])


def mirror_landmarks(landmarks: Sequence[Sequence[float]]) -> list[list[float]]:
    """Swap left and right body landmarks. Image coordinates stay put."""
    out = [list(p) for p in landmarks]
    for a, b in MIRROR_PAIRS:
        if a < len(out) and b < len(out):
            out[a], out[b] = out[b], out[a]
    return out


def _mid(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _frame(landmarks: Sequence[Sequence[float]]) -> tuple[tuple[float, float], float] | None:
    """Hip-center origin and torso-length scale. None if the torso is missing."""
    if not all(_usable(landmarks, i) for i in TORSO_INDEXES):
        return None
    ls, rs = _xy(landmarks[L_SHOULDER]), _xy(landmarks[R_SHOULDER])
    lh, rh = _xy(landmarks[L_HIP]), _xy(landmarks[R_HIP])
    shoulders = _mid(ls, rs)
    hips = _mid(lh, rh)
    scale = _dist(shoulders, hips)
    if scale < 1e-4:
        scale = _dist(ls, rs)
    if scale < 1e-4:
        return None
    return hips, scale


def _norm(point: Sequence[float], origin: tuple[float, float], scale: float) -> tuple[float, float]:
    x, y = _xy(point)
    return ((x - origin[0]) / scale, (y - origin[1]) / scale)


def assess(landmarks: Sequence[Sequence[float]] | None, *, reference: bool = False) -> dict:
    """Decide whether landmarks are a usable pose.

    reference=True is stricter: the host photo needs most of the limbs,
    because every later photo is compared with it.
    """
    if not landmarks or len(landmarks) < 33:
        return {"ok": False, "reason": "no_person"}
    torso_hits = sum(1 for i in TORSO_INDEXES if _usable(landmarks, i))
    torso_mean = sum(_vis(landmarks[i]) for i in TORSO_INDEXES) / 4.0
    if torso_hits < 4 or torso_mean < 0.45 or _frame(landmarks) is None:
        # A face-only crop often has shoulders but not hips.
        if torso_mean < 0.25 and torso_hits < 2:
            return {"ok": False, "reason": "no_person"}
        if torso_hits < 2 and torso_mean < 0.35:
            return {"ok": False, "reason": "no_person"}
        return {"ok": False, "reason": "partial"}
    origin, scale = _frame(landmarks)
    # Reject a speck-sized false pose. Real full-body torso is a real fraction of the frame.
    if scale < MIN_TORSO:
        return {"ok": False, "reason": "partial"}
    limb_joints = sum(1 for i in LIMB_JOINTS if _usable(landmarks, i))
    limb_bones = 0
    for a, b, _w, group in BONES:
        if group == "limb" and _usable(landmarks, a) and _usable(landmarks, b):
            limb_bones += 1
    if reference:
        if limb_bones < MIN_REFERENCE_LIMB_BONES or limb_joints < 6:
            return {"ok": False, "reason": "partial"}
    elif limb_joints < MIN_PLAYER_LIMBS:
        return {"ok": False, "reason": "partial"}
    return {"ok": True, "reason": None, "limb_bones": limb_bones, "scale": scale, "origin": origin}


def _angle(v: tuple[float, float]) -> float:
    return math.atan2(v[1], v[0])


def _ang_diff(a: float, b: float) -> float:
    d = (a - b + math.pi) % (2 * math.pi) - math.pi
    return abs(d)


def _metrics(ref: Sequence[Sequence[float]], player: Sequence[Sequence[float]]) -> dict | None:
    ref_frame = _frame(ref)
    player_frame = _frame(player)
    if ref_frame is None or player_frame is None:
        return None
    r0, rs = ref_frame
    p0, ps = player_frame

    angle_num = 0.0
    angle_den = 0.0
    shared_limbs = 0
    bones_used = 0

    def consider_bone(a_xy, b_xy, c_xy, d_xy, weight, group):
        nonlocal angle_num, angle_den, shared_limbs, bones_used
        rv = (b_xy[0] - a_xy[0], b_xy[1] - a_xy[1])
        pv = (d_xy[0] - c_xy[0], d_xy[1] - c_xy[1])
        if math.hypot(*rv) < 0.12 or math.hypot(*pv) < 0.12:
            return
        diff = _ang_diff(_angle(rv), _angle(pv))
        angle_num += weight * diff
        angle_den += weight
        bones_used += 1
        if group == "limb":
            shared_limbs += 1

    for a, b, weight, group in BONES:
        if not (_usable(ref, a) and _usable(ref, b) and _usable(player, a) and _usable(player, b)):
            continue
        consider_bone(_norm(ref[a], r0, rs), _norm(ref[b], r0, rs), _norm(player[a], p0, ps), _norm(player[b], p0, ps), weight, group)

    # Spine and head use derived points and still describe the pose.
    if all(_usable(ref, i) and _usable(player, i) for i in TORSO_INDEXES):
        r_sh = _mid(_norm(ref[L_SHOULDER], r0, rs), _norm(ref[R_SHOULDER], r0, rs))
        r_hip = _mid(_norm(ref[L_HIP], r0, rs), _norm(ref[R_HIP], r0, rs))
        p_sh = _mid(_norm(player[L_SHOULDER], p0, ps), _norm(player[R_SHOULDER], p0, ps))
        p_hip = _mid(_norm(player[L_HIP], p0, ps), _norm(player[R_HIP], p0, ps))
        consider_bone(r_hip, r_sh, p_hip, p_sh, 1.0, "torso")
        if _usable(ref, NOSE) and _usable(player, NOSE):
            consider_bone(r_sh, _norm(ref[NOSE], r0, rs), p_sh, _norm(player[NOSE], p0, ps), 0.35, "torso")

    if shared_limbs < MIN_SHARED_LIMB_BONES or angle_den <= 0:
        return None

    pos_num = 0.0
    pos_den = 0.0
    closeness: dict[int, float] = {}
    for index, weight in POS_JOINTS:
        if not (_usable(ref, index) and _usable(player, index)):
            continue
        rn = _norm(ref[index], r0, rs)
        pn = _norm(player[index], p0, ps)
        dist = _dist(rn, pn)
        pos_num += weight * dist
        pos_den += weight
        # 1 is the same place, falling off over about half a torso length.
        closeness[index] = math.exp(-dist / 0.42)

    if pos_den <= 0:
        return None

    angle_deg = math.degrees(angle_num / angle_den)
    pos_mean = pos_num / pos_den
    return {
        "angle_deg": angle_deg,
        "pos_mean": pos_mean,
        "shared_limbs": shared_limbs,
        "bones_used": bones_used,
        "closeness": closeness,
    }


def similarity_from_metrics(angle_deg: float, pos_mean: float) -> float:
    """Map raw pose error to 0–1 similarity. 0 error is exactly 1."""
    angle_sim = math.exp(-((max(0.0, angle_deg) / ANGLE_DIV) ** ANGLE_POW))
    pos_sim = math.exp(-((max(0.0, pos_mean) / POS_DIV) ** POS_POW))
    return ANGLE_WEIGHT * angle_sim + POS_WEIGHT * pos_sim


def to_percent(similarity: float) -> int:
    score = int(round(similarity * 100))
    if score >= 100:
        return 100
    if score < 1:
        return 1
    return score


def _finish(metrics: dict, mirrored: bool) -> dict:
    similarity = similarity_from_metrics(metrics["angle_deg"], metrics["pos_mean"])
    return {
        "ok": True,
        "reason": None,
        "score": to_percent(similarity),
        "similarity": similarity,
        "mirrored": mirrored,
        "angle_deg": round(metrics["angle_deg"], 2),
        "pos_mean": round(metrics["pos_mean"], 4),
        "closeness": {str(k): round(v, 3) for k, v in metrics["closeness"].items()},
    }


def compare_poses(reference: Sequence[Sequence[float]], player: Sequence[Sequence[float]]) -> dict:
    """Score player against reference. Never invents a score for a missing pose."""
    ref_gate = assess(reference, reference=True)
    if not ref_gate["ok"]:
        return {"ok": False, "reason": ref_gate["reason"], "score": None}
    player_gate = assess(player, reference=False)
    if not player_gate["ok"]:
        return {"ok": False, "reason": player_gate["reason"], "score": None}

    direct = _metrics(reference, player)
    flipped_player = mirror_landmarks(player)
    flipped = _metrics(reference, flipped_player)

    if direct is None and flipped is None:
        return {"ok": False, "reason": "partial", "score": None}

    use_mirror = False
    chosen = direct
    if flipped is not None and (direct is None or similarity_from_metrics(flipped["angle_deg"], flipped["pos_mean"]) > similarity_from_metrics(direct["angle_deg"], direct["pos_mean"]) + 1e-9):
        chosen = flipped
        use_mirror = True
    assert chosen is not None

    result = _finish(chosen, use_mirror)
    if use_mirror:
        # Closeness was keyed by mirrored indexes. Map it back onto the photo.
        remapped = {}
        swap = {}
        for a, b in MIRROR_PAIRS:
            swap[str(a)] = str(b)
            swap[str(b)] = str(a)
        for key, value in result["closeness"].items():
            remapped[swap.get(key, key)] = value
        result["closeness"] = remapped
    return result


def rank_entries(entries: Iterable[dict]) -> list[dict]:
    """Highest score first. Equal scores keep whoever arrived earlier."""
    return sorted(entries, key=lambda e: (-int(e["score"]), str(e.get("created_at", ""))))
