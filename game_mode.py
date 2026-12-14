"""Startup framing presets, independent of the game's recognition models."""

import numpy as np

CLASSIC = "classic"
FULL_BODY = "full_body"


def game_mode_choice(key, clicked=None):
    if key == ord("1"):
        return CLASSIC
    if key == ord("2"):
        return FULL_BODY
    return clicked if clicked in (CLASSIC, FULL_BODY) else None


def scoring_sprite(mode, sprite_alpha):
    # Full-length framing uses only overall foreground overlap, not named regions.
    return None if mode == FULL_BODY else sprite_alpha


def face_offset(points, offset_x, offset_y, mode):
    """Scale the decorative face offset with the apparent face size at a distance."""
    if mode == FULL_BODY:
        top = (points[0] + points[1]) / 2
        height = float(np.linalg.norm(points[2] - top))
        scale = np.clip(height / 150.0, 0.15, 1.0)
    else:
        scale = 1.0
    return points + np.array((offset_x * scale, offset_y * scale), dtype=np.float32)
