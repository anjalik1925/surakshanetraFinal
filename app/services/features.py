"""Real-time feature computation from multi-person skeleton frames.

Input keypoint convention: list of 25 joints per person, each [x, y, z].
We follow the Kinect/BODY_25 style indexing where joint 8 ≈ mid-hip. If your
upstream pose estimator uses a different index, change ``HIP_INDEX``.
"""
from __future__ import annotations

import math
from collections import deque
from typing import Deque

import numpy as np

HIP_INDEX = 8
# Approximate conversion from normalised skeleton units to metres.
# Tune this to your camera calibration.
UNIT_TO_METERS = 3.5


def torso_center(kp: list[list[float]]) -> np.ndarray:
    """Return a stable 3D centre point for a person (mid-hip joint)."""
    arr = np.asarray(kp, dtype=np.float32)
    if arr.shape[0] > HIP_INDEX:
        return arr[HIP_INDEX]
    return arr.mean(axis=0)


def distance_meters(a: list[list[float]], b: list[list[float]]) -> float:
    """Euclidean distance between two persons' torso centres, in metres."""
    d = float(np.linalg.norm(torso_center(a) - torso_center(b)))
    return round(d * UNIT_TO_METERS, 2)


def motion_intensity(window: Deque[list[list[float]]]) -> float:
    """Mean joint velocity across the sliding window → 0–100 %."""
    if len(window) < 2:
        return 0.0
    frames = np.asarray(window, dtype=np.float32)  # [T, 25, 3]
    diffs = np.linalg.norm(np.diff(frames, axis=0), axis=-1)  # [T-1, 25]
    mean_v = float(diffs.mean())
    # Map to 0..100 with a soft cap — tune 0.25 to your data.
    return round(min(mean_v / 0.25, 1.0) * 100, 1)


def classify_interaction(distance_m: float, motion: float) -> str:
    """Rule-based interaction label used alongside the SNN+LSTM output."""
    if distance_m > 4:
        return "idle"
    if motion > 70 and distance_m < 2:
        return "aggressive"
    if motion > 35 and distance_m < 3:
        return "approaching"
    return "conversation"


def flatten_window(window: Deque[list[list[float]]]) -> np.ndarray:
    """Return [T, 75] tensor expected by the SNN+LSTM model."""
    arr = np.asarray(window, dtype=np.float32)  # [T, 25, 3]
    return arr.reshape(arr.shape[0], -1)


def is_finite(x: float) -> bool:
    return not (math.isnan(x) or math.isinf(x))