"""Cosmetic arcade decals: no changes to scoring, gestures or adaptation."""

import math
import random
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw
from decal_tracking import stick_line, draw_lines

MAHORAGA_SLASH_LIFETIME = 5.0
MAHORAGA_SLASH_WIDTH = 3
PLAYER_SLASH_WIDTH = 6
PLAYER_DUST_OPACITY = 0.45
REFERENCE_HEIGHT = 480
SLASH_ANGLES = {
    "HORIZONTAL SLASH": 0,
    "VERTICAL SLASH": math.pi / 2,
    "RIGHT DIAGONAL SLASH": -math.pi / 4,
    "LEFT DIAGONAL SLASH": math.pi / 4,
}


@dataclass(frozen=True)
class Decal:
    x: float
    y: float
    angle: float
    size: float
    created: float
    opacity: float = 0.85
    shape: tuple = ()


def bounds(mask):
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)


def paint(frame, mask, decals, box, width, now=None):
    """Rasterize only the bounding rectangle of the current silhouette."""
    if not decals or box is None:
        return frame
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    roi = frame[y0:y1, x0:x1]
    silhouette = mask[y0:y1, x0:x1]
    scale = max(1, round(width * frame.shape[0] / REFERENCE_HEIGHT))
    for d in decals:
        opacity = d.opacity
        if now is not None:
            opacity *= max(0.0, 1 - (now - d.created) / MAHORAGA_SLASH_LIFETIME)
        if opacity <= 0:
            continue
        cx, cy = d.x * w, d.y * h
        radius = d.size * h
        # A small local raster avoids allocating a full-frame bitmap per decal.
        if d.shape:
            points = [
                (cx + radius * r * math.cos(a), cy + radius * r * math.sin(a)) for a, r in d.shape
            ]
            color = (42, 68, 100)
        else:
            dx, dy = math.cos(d.angle) * radius, math.sin(d.angle) * radius
            points = [(cx - dx, cy - dy), (cx + dx, cy + dy)]
            color = (12, 12, 105)
        pad = scale + 2
        l = max(0, math.floor(min(p[0] for p in points)) - pad)
        t = max(0, math.floor(min(p[1] for p in points)) - pad)
        r = min(w, math.ceil(max(p[0] for p in points)) + pad + 1)
        b = min(h, math.ceil(max(p[1] for p in points)) + pad + 1)
        if r <= l or b <= t:
            continue
        alpha_image = Image.new("L", (r - l, b - t))
        draw = ImageDraw.Draw(alpha_image)
        local = [(round(px - l), round(py - t)) for px, py in points]
        if d.shape:
            draw.polygon(local, fill=255)
        else:
            draw.line(local, fill=255, width=scale)
        alpha = (np.asarray(alpha_image, dtype=np.float32) / 255 * opacity * silhouette[t:b, l:r])[
            ..., None
        ]
        dest = roi[t:b, l:r]
        dest[:] = np.rint(dest * (1 - alpha) + np.asarray(color) * alpha).astype(np.uint8)
    return frame


class HitEffects:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.reset()

    def reset(self):
        self.mahoraga = []
        self.player = []
        self.player_lines = []

    def mahoraga_hit(self, kind, now, mask):
        if kind not in SLASH_ANGLES:
            return
        ys, xs = np.nonzero(mask > 0.5)
        if not len(xs):
            return
        i = self.rng.randrange(len(xs))
        self.mahoraga.append(
            Decal(
                xs[i] / mask.shape[1],
                ys[i] / mask.shape[0],
                SLASH_ANGLES[kind],
                self.rng.uniform(0.09, 0.24),
                now,
            )
        )

    def draw_mahoraga(self, frame, alpha, now):
        self.mahoraga[:] = [d for d in self.mahoraga if now - d.created < MAHORAGA_SLASH_LIFETIME]
        if not self.mahoraga:
            return frame
        h, w = alpha.shape
        return paint(frame.copy(), alpha, self.mahoraga, (0, 0, w, h), MAHORAGA_SLASH_WIDTH, now)

    def player_hit(self, zone, mask, now, axes=None):
        if mask is None:
            return
        visible = mask > 0.65
        box = bounds(visible)
        if box is None:
            return
        x0, y0, x1, y1 = box
        ys, xs = np.nonzero(visible & zone.mask(*visible.shape))
        if not len(xs):
            return
        if zone.kind == "line":
            self.player_lines.extend(stick_line(zone, visible, axes or {}))
        else:
            for _ in range(self.rng.randint(4, 8)):
                i = self.rng.randrange(len(xs))
                shape = tuple((a * math.tau / 12, self.rng.uniform(0.55, 1.0)) for a in range(12))
                self.player.append(
                    Decal(
                        (xs[i] - x0) / (x1 - x0),
                        (ys[i] - y0) / (y1 - y0),
                        0,
                        self.rng.uniform(0.025, 0.075),
                        now,
                        self.rng.uniform(0.5, 1) * PLAYER_DUST_OPACITY,
                        shape,
                    )
                )

    def draw_player(self, frame, mask, axes=None):
        if mask is None or not (self.player or self.player_lines):
            return frame
        visible = mask > 0.65
        paint(frame, visible, self.player, bounds(visible), PLAYER_SLASH_WIDTH)
        return draw_lines(
            frame,
            visible,
            self.player_lines,
            axes or {},
            round(PLAYER_SLASH_WIDTH * frame.shape[0] / REFERENCE_HEIGHT),
        )
