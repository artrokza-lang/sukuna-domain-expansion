"""Pose-relative coordinates for cosmetic AR graphics only.

These transforms are not used in game scoring or zone generation.
"""

import math
from dataclasses import dataclass
import numpy as np
from PIL import Image, ImageDraw

# Existing pose model; each pair defines a local coordinate frame for artwork.
PAIRS = (
    (7, 8),
    (9, 10),
    (11, 12),
    (11, 23),
    (12, 24),
    (23, 24),
    (11, 13),
    (13, 15),
    (12, 14),
    (14, 16),
    (23, 25),
    (25, 27),
    (24, 26),
    (26, 28),
    (15, 19),
    (16, 20),
    (27, 31),
    (28, 32),
)


def anchors(result, shape):
    points = getattr(getattr(result, "pose_landmarks", None), "landmark", None)
    if points is None:
        return {}
    h, w = shape[:2]
    result = {}
    for pair in PAIRS:
        a, b = (points[i] for i in pair)
        if min(getattr(a, "visibility", 1), getattr(b, "visibility", 1)) < 0.55:
            continue
        start = np.array((a.x * w, a.y * h), dtype=float)
        end = np.array((b.x * w, b.y * h), dtype=float)
        if np.isfinite(start).all() and np.isfinite(end).all() and np.linalg.norm(end - start) >= 4:
            result[pair] = (start, end)
    return result


def local(point, axis):
    a, b = axis
    v = b - a
    n = np.array((-v[1], v[0]))
    d = np.asarray(point) - a
    denom = float(v @ v)
    return float(d @ v / denom), float(d @ n / denom)


def screen(uv, axis):
    a, b = axis
    v = b - a
    return a + uv[0] * v + uv[1] * np.array((-v[1], v[0]))


@dataclass(frozen=True)
class Piece:
    pair: tuple
    a: tuple
    b: tuple


def stick_line(zone, visible, axes):
    """Store short visible pieces of an on-screen graphic in local coordinates."""
    if not axes:
        return []
    h, w = visible.shape
    x, y, angle, *_ = zone.values
    center = np.array((x * w, y * h))
    direction = np.array((math.cos(angle), math.sin(angle)))
    length = math.hypot(w, h)
    step = max(2.0, h / 240)
    samples = center + np.arange(-length, length + step, step)[:, None] * direction
    pieces = []
    active = None
    for p, q in zip(samples[:-1], samples[1:]):
        mid = (p + q) / 2
        ix, iy = np.rint(mid).astype(int)
        if not (0 <= ix < w and 0 <= iy < h and visible[iy, ix]):
            active = None
            continue

        def distance(pair):
            a, b = axes[pair]
            v = b - a
            t = np.clip((mid - a) @ v / (v @ v), 0, 1)
            return np.linalg.norm(mid - (a + t * v))

        pair = min(axes, key=distance)
        if active == pair:
            prev = pieces[-1]
            pieces[-1] = Piece(pair, prev.a, local(q, axes[pair]))
        else:
            pieces.append(Piece(pair, local(p, axes[pair]), local(q, axes[pair])))
        active = pair
    return pieces


def draw_lines(frame, mask, pieces, axes, width):
    # One shared alpha layer; unavailable anchors hide rather than jump.
    if not pieces or not axes:
        return frame
    h, w = mask.shape
    layer = Image.new("L", (w, h))
    draw = ImageDraw.Draw(layer)
    for piece in pieces:
        axis = axes.get(piece.pair)
        if axis is None:
            continue
        a, b = screen(piece.a, axis), screen(piece.b, axis)
        draw.line([tuple(a), tuple(b)], fill=217, width=max(1, width))
    alpha = np.asarray(layer, dtype=np.float32) / 255 * mask
    pixels = alpha > 0
    a = alpha[pixels, None]
    frame[pixels] = np.rint(frame[pixels] * (1 - a) + np.array((12, 12, 105)) * a).astype(np.uint8)
    return frame
