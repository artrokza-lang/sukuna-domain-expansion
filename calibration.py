import json
import math
import tempfile
from pathlib import Path

import numpy as np

DEFAULT = (1.0, 1.0, 0.0, 0.0)
MODES = ("classic", "full_body")
LIMITS = ((0.5, 2.0), (0.5, 2.0), (-0.6, 0.6), (-0.6, 0.6))
ADJUSTMENTS = {
    "wide": (0, 0.05),
    "narrow": (0, -0.05),
    "tall": (1, 0.05),
    "short": (1, -0.05),
    "left": (2, -0.04),
    "right": (2, 0.04),
    "up": (3, -0.04),
    "down": (3, 0.04),
}


def load_profiles(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            mode: tuple(values)
            for mode, values in data.items()
            if mode in MODES
            and isinstance(values, list)
            and len(values) == 4
            and all(
                type(v) in (float, int) and math.isfinite(v) and lo <= v <= hi
                for v, (lo, hi) in zip(values, LIMITS)
            )
        }
    except (OSError, ValueError, AttributeError):
        return {}


def save_profiles(path, profiles):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as file:
        temp = Path(file.name)
    try:
        temp.write_text(json.dumps(profiles, indent=2), encoding="utf-8")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def adjust(values, action):
    if action == "reset_mask":
        return DEFAULT
    axis, step = ADJUSTMENTS[action]
    changed = list(values)
    lo, hi = LIMITS[axis]
    changed[axis] = round(min(hi, max(lo, changed[axis] + step)), 3)
    return tuple(changed)


def fit_points(points, values):
    width, height, dx, dy = values
    if values == DEFAULT:
        return points
    top = (points[0] + points[1]) / 2
    across = points[1] - points[0]
    down = points[2] - top
    center = top + 0.5 * down
    basis = np.column_stack((across, down))
    if abs(np.linalg.det(basis)) < 1e-4:
        return points
    local = np.linalg.solve(basis, (points - center).T).T
    local = local * np.array([width, height]) + np.array([dx, dy])
    return np.float32(center + local @ basis.T)


def body_in_frame(pose):
    landmarks = getattr(getattr(pose, "pose_landmarks", None), "landmark", ())
    return len(landmarks) >= 33 and all(
        p.visibility >= 0.5 and 0.04 <= p.x <= 0.96 and 0.04 <= p.y <= 0.96
        for p in (landmarks[i] for i in (0, 11, 12, 23, 24, 25, 26))
    )
