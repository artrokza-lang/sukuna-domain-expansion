"""Soft screen-space relighting for the fictional fire VFX (BGR camera frames)."""

import math
import numpy as np

# Adjustable artistic parameters. Radius is measured relative to image width.
ARROW_INTENSITY = 0.58
PALM_INTENSITY = 2.40  # five times the previous source intensity
WARM_BGR = (0.52, 0.94, 1.0)


def _clamp(x, a, b):
    return max(a, min(b, x))


def _pulse(now, phase=0.0):
    # Smooth, low-amplitude variation; no strobing.
    return (
        1
        + 0.055 * math.sin(2 * math.pi * 1.25 * now + phase)
        + 0.025 * math.sin(2 * math.pi * 2.1 * now + phase)
    )


def palm_sources(hands, now):
    lights = []
    for side, points in hands.items():
        if len(points) != 21:
            continue
        centers = [points[i][:2] for i in (0, 5, 9, 13, 17)]
        center = tuple(sum(p[i] for p in centers) / len(centers) for i in (0, 1))
        palm_width = math.dist(points[5][:2], points[17][:2])
        palm_length = math.dist(points[0][:2], points[9][:2])
        radius = _clamp(3.6 * max(palm_width, palm_length), 0.17, 0.38)
        lights.append(
            (center, center, radius, PALM_INTENSITY * _pulse(now, 0 if side == "Left" else 1.9))
        )
    return lights


def arrow_sources(points, now):
    if points is None:
        return []
    left, right = points
    radius = _clamp(0.60 * math.dist(left, right), 0.18, 0.38)
    return [(left, right, radius, ARROW_INTENSITY * _pulse(now, 0.8))]


def relight(frame, sources):
    """Diffuse warm light from points or segments, attenuated by screen distance.

    A compact smooth falloff limits changes to nearby pixels. Existing texture
    and highlights are retained; this is a 2D lighting approximation, not 3D.
    """
    if not sources:
        return frame
    h, w = frame.shape[:2]
    field = np.zeros((h, w), np.float32)
    for a, b, radius, strength in sources:
        if (
            not all(math.isfinite(v) for v in (*a, *b, radius, strength))
            or radius <= 0
            or strength <= 0
        ):
            continue
        ax, ay = (v * w for v in a)
        bx, by = (v * w for v in b)
        r = radius * w
        x0, y0 = max(0, int(math.floor(min(ax, bx) - r))), max(0, int(math.floor(min(ay, by) - r)))
        x1, y1 = min(w, int(math.ceil(max(ax, bx) + r)) + 1), min(
            h, int(math.ceil(max(ay, by) + r)) + 1
        )
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.ogrid[y0:y1, x0:x1]
        dx, dy = bx - ax, by - ay
        length2 = dx * dx + dy * dy
        t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / max(length2, 1e-6), 0, 1)
        d2 = ((xx - ax - t * dx) ** 2 + (yy - ay - t * dy) ** 2) / (r * r)
        falloff = np.clip(1 - d2, 0, 1) ** 2 / (1 + 3 * d2)
        field[y0:y1, x0:x1] += (strength * falloff).astype(np.float32)
    ys, xs = np.nonzero(field > 1e-5)
    if not len(xs):
        return frame
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    illumination = field[y0:y1, x0:x1][..., None]
    roi = frame[y0:y1, x0:x1]
    base = roi.astype(np.float32) / 255
    luminance = base[..., 0] * 0.114 + base[..., 1] * 0.587 + base[..., 2] * 0.299
    diffuse = (0.25 + 0.75 * np.sqrt(luminance))[..., None]
    light = illumination * diffuse * np.asarray(WARM_BGR, dtype=np.float32)
    # Keep the old response at modest intensity and smoothly compress strong
    # highlights instead of abruptly clipping the fivefold stronger palms.
    light = np.where(
        light <= 0.60, light, 0.60 + 0.40 * (-np.expm1(-np.maximum(light - 0.60, 0) / 0.40))
    )
    roi[:] = np.rint(np.clip(base + (1 - base) * light, 0, 1) * 255).astype(np.uint8)
    return frame
