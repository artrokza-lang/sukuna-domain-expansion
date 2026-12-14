"""Animated transparent VFX sprite mapped to two screen landmarks."""

from pathlib import Path
import math
import numpy as np
from PIL import Image

HEAD_SCALE = 5.0


def head_scale_at(t):
    """Full enlargement of the broad head, smooth transition to original tail."""
    u = np.clip((np.asarray(t) - 0.32) / (0.78 - 0.32), 0, 1)
    return 1 + (HEAD_SCALE - 1) * (1 - u * u * (3 - 2 * u))


def tapered_inverse(points, transform, source_left, source_right):
    """Inverse map for rendering, expanding only the transverse sprite axis."""
    inv = np.linalg.inv(transform[:, :2])
    src = (np.asarray(points, dtype=float) - transform[:, 2]) @ inv.T
    a, b = np.asarray(source_left), np.asarray(source_right)
    axis = b - a
    length = np.linalg.norm(axis)
    unit = axis / length
    normal = np.array([-unit[1], unit[0]])
    relative = src - a
    along = relative @ unit
    across = relative @ normal
    return (
        a + along[..., None] * unit + (across / head_scale_at(along / length))[..., None] * normal
    )


def anchor_transform(source_left, source_right, target_left, target_right):
    """Forward 2D affine transform; both endpoints map exactly."""
    a, b, c, d = [
        np.asarray(p, dtype=float) for p in (source_left, source_right, target_left, target_right)
    ]
    s, t = b - a, d - c
    length = np.linalg.norm(s)
    if length < 1e-6 or np.linalg.norm(t) < 1e-6:
        return None
    s_normal = np.array([-s[1], s[0]])
    t_normal = np.array([-t[1], t[0]])
    # If hands reverse on screen, mirror rather than turning the flame upside down.
    if s[0] * t[0] < 0:
        t_normal *= -1
    mat = np.column_stack((t, t_normal)) @ np.linalg.inv(np.column_stack((s, s_normal)))
    return np.column_stack((mat, c - mat @ a))


class ArrowSprite:
    def __init__(self, path=None):
        path = Path(path) if path else Path(__file__).with_name("Ashura-flame-loop-sparks.png")
        self.frames = []
        self.frame_ends = []
        self.duration = 0.0
        with Image.open(path) as image:
            for i in range(getattr(image, "n_frames", 1)):
                image.seek(i)
                frame = image.convert("RGBA")
                frame.thumbnail((960, 960), Image.Resampling.LANCZOS)
                self.frames.append(frame)
                self.duration += max(1.0, float(image.info.get("duration", 50))) / 1000
                self.frame_ends.append(self.duration)
        w, h = self.frames[0].size
        self.left = (0.044 * w, 0.56 * h)
        self.right = (0.971 * w, 0.12 * h)

    def frame_at(self, elapsed):
        import bisect

        phase = max(0.0, elapsed) % self.duration
        return self.frames[min(len(self.frames) - 1, bisect.bisect_right(self.frame_ends, phase))]

    def draw(self, frame, left, right, elapsed):
        """RGBA sprite over an OpenCV BGR frame; neither anchor depends on zoom."""
        h, w = frame.shape[:2]
        left, right = tuple(v * w for v in left[:2]), tuple(v * w for v in right[:2])
        if not all(math.isfinite(v) for v in (*left, *right)) or math.dist(left, right) < 4:
            return frame
        transform = anchor_transform(self.left, self.right, left, right)
        # Inverse-mapped mesh: expands the head perpendicular to the two-hand
        # axis, preserves both anchor points and the original tail geometry.
        step = 16
        xs = np.append(np.arange(0, w, step), w)
        ys = np.append(np.arange(0, h, step), h)
        xx, yy = np.meshgrid(xs, ys)
        mapped = tapered_inverse(np.stack((xx, yy), axis=-1), transform, self.left, self.right)
        mesh = []
        for j in range(len(ys) - 1):
            for i in range(len(xs) - 1):
                quad = tuple(
                    np.concatenate(
                        (mapped[j, i], mapped[j + 1, i], mapped[j + 1, i + 1], mapped[j, i + 1])
                    )
                )
                mesh.append(((int(xs[i]), int(ys[j]), int(xs[i + 1]), int(ys[j + 1])), quad))
        overlay = self.frame_at(elapsed).transform(
            (w, h), Image.Transform.MESH, mesh, resample=Image.Resampling.BILINEAR
        )
        rgba = np.asarray(overlay)
        alpha = rgba[:, :, 3:4].astype(np.float32) / 255
        frame[:] = np.rint(frame * (1 - alpha) + rgba[:, :, :3][:, :, ::-1] * alpha).astype(
            np.uint8
        )
        return frame
