"""Lightweight display-only Shrine scenery and silhouette lighting."""

from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image
from game_mode import FULL_BODY
from game_config import DOMAIN_MASK_THRESHOLD, DOMAIN_EDGE_INSET

SHRINE_PATH = Path(__file__).with_name("domain_shrine.png")
FULL_LIGHT = (0.32, 0.38, 0.49, 1.10, 1.08, 0.72, 0.36)
SEATED_LIGHT = (0.28, 0.32, 0.40, 0.96, 1.10, 0.74, 0.36)
FULL_STOPS = (0.0, 0.12, 0.21, 0.34, 0.57, 0.79, 1.0)
SEATED_STOPS = (0.0, 0.17, 0.29, 0.45, 0.65, 0.82, 1.0)


@lru_cache(maxsize=4)
def shrine_layers(w, h):
    """Cache the supplied replacement backdrop (no lower teeth in this artwork)."""
    with Image.open(SHRINE_PATH) as img:
        bg = np.asarray(img.convert("RGB").resize((w, h), Image.Resampling.BILINEAR))[
            :, :, ::-1
        ].copy()
    return bg


def light_profile(mask, mode):
    """A smooth vertical light band relative to the visible person, not a model."""
    h = mask.shape[0]
    rows = np.flatnonzero((mask > 0.65).any(axis=1))
    if not len(rows):
        return np.ones((h, 1, 1), np.float32)
    t = (np.arange(h, dtype=np.float32) - rows[0]) / max(1, rows[-1] - rows[0])
    stops, gains = (FULL_STOPS, FULL_LIGHT) if mode == FULL_BODY else (SEATED_STOPS, SEATED_LIGHT)
    return np.interp(t, stops, gains).astype(np.float32)[:, None, None]


def clean_silhouette(mask):
    """Trim uncertain pixels on the display-only silhouette boundary."""
    # NaN already compares false. Avoid allocating a second float mask.
    core = mask >= DOMAIN_MASK_THRESHOLD
    for _ in range(max(0, int(DOMAIN_EDGE_INSET))):
        p = np.pad(core, 1, mode="edge")
        core = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return core.astype(np.float32)


def compose_domain(frame, mask, mode, pose_result=None):
    h, w = frame.shape[:2]
    bg = shrine_layers(w, h) if mode == FULL_BODY else np.zeros_like(frame)
    if mask is None or mask.shape != (h, w):
        return bg.copy()
    a = clean_silhouette(mask)[..., None]
    lit = np.minimum(frame * light_profile(mask, mode), 255.0)
    return (lit * a + bg * (1 - a)).astype(np.uint8)
