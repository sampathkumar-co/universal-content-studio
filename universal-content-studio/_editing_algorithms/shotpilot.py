"""Shotpilot motion estimation and steadiness, extracted from the pinned MIT source."""
from dataclasses import dataclass

import cv2
import numpy as np


MIN_FEATURES = 30  # below this many tracked points we consider tracking failed


FEATURE_PARAMS = dict(maxCorners=400, qualityLevel=0.01, minDistance=12, blockSize=7)


LK_PARAMS = dict(
    winSize=(21, 21),
    maxLevel=3,
    criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
)


@dataclass
class FrameMotion:
    frame: int
    t: float
    dx: float
    dy: float
    da: float  # rotation [rad]
    ds: float  # scale change (zoom), 0 = none
    n_features: int
    tracking_failed: bool


def _estimate_pair(prev_gray: np.ndarray, gray: np.ndarray) -> tuple[float, float, float, float, int]:
    """Global prev->curr transform: (dx, dy, da, ds, n_inliers)."""
    pts = cv2.goodFeaturesToTrack(prev_gray, **FEATURE_PARAMS)
    if pts is None or len(pts) < MIN_FEATURES:
        return 0.0, 0.0, 0.0, 0.0, 0

    nxt, status, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, pts, None, **LK_PARAMS)
    if nxt is None:
        return 0.0, 0.0, 0.0, 0.0, 0

    ok = status.ravel() == 1
    src, dst = pts[ok], nxt[ok]
    if len(src) < MIN_FEATURES:
        return 0.0, 0.0, 0.0, 0.0, int(len(src))

    matrix, inliers = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=3.0)
    if matrix is None:
        return 0.0, 0.0, 0.0, 0.0, int(len(src))

    dx, dy = float(matrix[0, 2]), float(matrix[1, 2])
    da = float(np.arctan2(matrix[1, 0], matrix[0, 0]))
    scale = float(np.hypot(matrix[0, 0], matrix[1, 0]))
    n_inliers = int(inliers.sum()) if inliers is not None else int(len(src))
    return dx, dy, da, scale - 1.0, n_inliers


ROTATION_WEIGHT = 320.0


ZOOM_WEIGHT = 320.0


SCORE_WINDOW_S = 0.5          # rolling-RMS window of acceleration


ABS_THRESHOLD_FLOOR = 0.35    # px/frame^2 — below this we do not treat motion as rough


def smoothness_score(motions: list[FrameMotion], fps: float) -> np.ndarray:
    """Per-frame score: rolling RMS of global-motion acceleration (lower = smoother)."""
    velocity = np.array([
        [m.dx, m.dy, m.da * ROTATION_WEIGHT, m.ds * ZOOM_WEIGHT] for m in motions
    ])
    accel = np.zeros_like(velocity)
    accel[1:] = np.diff(velocity, axis=0)
    accel_mag = np.linalg.norm(accel, axis=1)

    # window may not exceed the signal — np.convolve(mode="same") returns the
    # kernel's length for clips shorter than the window (sub-second accidental shots)
    window = min(max(3, int(SCORE_WINDOW_S * fps)), max(1, len(accel_mag)))
    kernel = np.ones(window) / window
    score = np.sqrt(np.convolve(accel_mag**2, kernel, mode="same"))

    # Failed tracking = no confidence in the measurement, treat it as rough.
    failed = np.array([m.tracking_failed for m in motions])
    failed[0] = False  # the first frame has no pair, that is not a tracking failure
    score[failed] = max(score.max(), ABS_THRESHOLD_FLOOR * 10)
    return score
