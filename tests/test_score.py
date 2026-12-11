"""Pose similarity, without the camera model."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pose_score import assess, compare_poses, mirror_landmarks, rank_entries


def _blank():
    return [[0.5, 0.5, 0.0] for _ in range(33)]


def standing():
    """A full body, arms down, facing the camera."""
    lm = _blank()

    def put(i, x, y, v=1.0):
        lm[i] = [x, y, v]

    put(0, 0.50, 0.16)
    put(11, 0.42, 0.28)
    put(12, 0.58, 0.28)
    put(13, 0.40, 0.42)
    put(14, 0.60, 0.42)
    put(15, 0.40, 0.55)
    put(16, 0.60, 0.55)
    put(23, 0.45, 0.52)
    put(24, 0.55, 0.52)
    put(25, 0.44, 0.70)
    put(26, 0.56, 0.70)
    put(27, 0.43, 0.88)
    put(28, 0.57, 0.88)
    return lm


def arms_up(lm):
    out = [p[:] for p in lm]
    out[13] = [0.40, 0.18, 1]
    out[14] = [0.60, 0.18, 1]
    out[15] = [0.42, 0.08, 1]
    out[16] = [0.58, 0.08, 1]
    return out


def shift_scale(lm, scale, dx, dy):
    return [[0.5 + (p[0] - 0.5) * scale + dx, 0.5 + (p[1] - 0.5) * scale + dy, p[2]] for p in lm]


class ScoreTests(unittest.TestCase):
    def test_same_landmarks_are_100(self):
        pose = arms_up(standing())
        result = compare_poses(pose, pose)
        self.assertTrue(result["ok"])
        self.assertEqual(result["score"], 100)
        self.assertFalse(result["mirrored"])

    def test_moved_and_scaled_pose_still_matches(self):
        pose = arms_up(standing())
        moved = shift_scale(pose, 0.55, 0.12, -0.05)
        result = compare_poses(pose, moved)
        self.assertEqual(result["score"], 100)

    def test_mirror_copy_matches(self):
        pose = standing()
        # One arm up so the pose is not left-right symmetric.
        pose[15] = [0.28, 0.16, 1]
        pose[13] = [0.32, 0.22, 1]
        result = compare_poses(pose, mirror_landmarks(pose))
        self.assertTrue(result["ok"])
        self.assertEqual(result["score"], 100)
        self.assertTrue(result["mirrored"])

    def test_different_pose_scores_lower(self):
        down = standing()
        up = arms_up(standing())
        same = compare_poses(up, up)
        different = compare_poses(up, down)
        self.assertEqual(same["score"], 100)
        self.assertLessEqual(different["score"], 60)
        self.assertGreaterEqual(same["score"] - different["score"], 30)

    def test_small_noise_stays_high(self):
        pose = standing()
        noisy = [[p[0] + 0.004, p[1] - 0.003, p[2]] for p in pose]
        result = compare_poses(pose, noisy)
        self.assertGreaterEqual(result["score"], 90)

    def test_no_person_and_partial_have_no_score(self):
        missing = assess(None)
        self.assertFalse(missing["ok"])
        self.assertEqual(missing["reason"], "no_person")
        self.assertIsNone(compare_poses(standing(), None)["score"])
        face_only = _blank()
        face_only[0] = [0.5, 0.4, 1]
        face_only[11] = [0.4, 0.5, 0.2]
        gate = assess(face_only, reference=True)
        self.assertFalse(gate["ok"])
        self.assertIsNone(compare_poses(face_only, standing())["score"])

    def test_ranking_order(self):
        ranked = rank_entries(
            [
                {"name": "Bea", "score": 40, "created_at": "2026-01-01T00:00:02+00:00"},
                {"name": "Alex", "score": 90, "created_at": "2026-01-01T00:00:03+00:00"},
                {"name": "Cam", "score": 90, "created_at": "2026-01-01T00:00:01+00:00"},
            ]
        )
        self.assertEqual([e["name"] for e in ranked], ["Cam", "Alex", "Bea"])


if __name__ == "__main__":
    unittest.main()
