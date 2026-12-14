"""Persistent, order-independent arena damage and cached panoramic display."""

from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from game_mode import CLASSIC

ASSETS = Path(__file__).with_name("scenery")
CLEAN, DOMAIN, ASHURA, CRATER = "clean", "domain", "ashura", "crater"
SEATED_BACKGROUND_ZOOM = 1.35


class Arena:
    def __init__(self):
        self.reset()

    def reset(self, adapted=False):
        if adapted and getattr(self, "domain_pending", False):
            self.record_domain()
        self.domain_pending = False
        if not adapted:
            self.domain_used = False
            self.ashura_used = False

    def begin_domain(self):
        self.domain_pending = True

    def finish_domain(self, active):
        if self.domain_pending and not active:
            self.domain_pending = False
            self.record_domain()

    def record_domain(self):
        self.domain_used = True

    def record_ashura(self):
        self.ashura_used = True

    @property
    def stage(self):
        if self.domain_used and self.ashura_used:
            return CRATER
        if self.domain_used:
            return DOMAIN
        if self.ashura_used:
            return ASHURA
        return CLEAN


@lru_cache(maxsize=4)
def _source(stage):
    with Image.open(ASSETS / (stage + ".png")) as im:
        return im.convert("RGB")


@lru_cache(maxsize=16)
def panorama(stage, mode, height, left_width, right_width):
    """One common panoramic viewport, split at the divider, never stretched."""
    im = _source(stage)
    width = left_width + right_width
    iw, ih = im.size
    zoom = SEATED_BACKGROUND_ZOOM if mode == CLASSIC else 1.0
    scale = max(width / iw, height / ih) * zoom
    crop_w, crop_h = width / scale, height / scale
    x = (iw - crop_w) / 2
    # Keep the horizon and pavement visible in seated mode as well.
    y = (ih - crop_h) * 0.60
    view = im.resize((width, height), Image.Resampling.BILINEAR, box=(x, y, x + crop_w, y + crop_h))
    bgr = np.asarray(view)[:, :, ::-1].copy()
    bgr.setflags(write=False)
    return bgr[:, :left_width], bgr[:, left_width:]


@lru_cache(maxsize=16)
def red_previews(stage, mode, height, left_width, right_width, blur=True):
    """Tint both cached panorama halves, optionally blurring the preparation."""
    from domain_preview import PREVIEW_RED_OPACITY, PREVIEW_RED_BGR

    def tint(bg):
        if blur:
            rgb = Image.fromarray(bg[:, :, ::-1]).filter(
                ImageFilter.GaussianBlur(radius=max(3, height * 0.026))
            )
            bg = np.asarray(rgb)[:, :, ::-1]
        return (
            bg * (1 - PREVIEW_RED_OPACITY) + np.array(PREVIEW_RED_BGR) * PREVIEW_RED_OPACITY
        ).astype(np.uint8)

    return tuple(tint(bg) for bg in panorama(stage, mode, height, left_width, right_width))


def red_preview(stage, mode, height, left_width, right_width):
    return red_previews(stage, mode, height, left_width, right_width)[1]


@lru_cache(maxsize=8)
def domain_backdrops(mode, height, left_width, right_width, boost=False):
    """Original domain appearance; keep the hue neutral after confirmation."""
    from domain_scene import shrine_layers
    from game_mode import FULL_BODY

    left = np.zeros((height, left_width, 3), np.uint8)
    right = (
        shrine_layers(right_width, height)
        if mode == FULL_BODY
        else np.zeros((height, right_width, 3), np.uint8)
    )
    if boost:
        from domain_preview import PREVIEW_RED_OPACITY, PREVIEW_RED_BGR

        left, right = tuple(
            (
                bg * (1 - PREVIEW_RED_OPACITY) + np.array(PREVIEW_RED_BGR) * PREVIEW_RED_OPACITY
            ).astype(np.uint8)
            for bg in (left, right)
        )
    return left, right


def battle_backgrounds(
    arena,
    mode,
    height,
    left_width,
    right_width,
    domain_active,
    sign_preview,
    ashura_state,
    palms_boost,
):
    arena.finish_domain(domain_active)
    if domain_active:
        return domain_backdrops(mode, height, left_width, right_width, palms_boost)
    if palms_boost:
        return red_previews(arena.stage, mode, height, left_width, right_width, False)
    if sign_preview and ashura_state == "idle":
        return red_previews(arena.stage, mode, height, left_width, right_width)
    return panorama(arena.stage, mode, height, left_width, right_width)


def compose_player(frame, mask, background, pose_result=None, domain_active=False, mode=CLASSIC):
    """Compose only the player over the stage; recognition never receives this."""
    from domain_scene import clean_silhouette, light_profile

    h, w = frame.shape[:2]
    if mask is None or mask.shape != (h, w):
        return background.copy()
    # The cleaned silhouette is binary. Copy actual foreground pixels rather
    # than performing two full-frame floating-point alpha multiplications.
    visible = clean_silhouette(mask).astype(bool)
    output = background.copy()
    if domain_active:
        lit = np.minimum(frame * light_profile(mask, mode), 255).astype(np.uint8)
    else:
        lit = frame
    np.copyto(output, lit, where=visible[..., None])
    return output
