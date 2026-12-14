"""Random screen-space arcade challenges, independent of physical anatomy."""

import math
import random
from dataclasses import dataclass
import numpy as np
from difficulty import EASY, MEDIUM, HARD, ATTACK_INTERVALS, COUNTER_DAMAGE, SlashBrain

MAX_HP = 20
WARNING_SECONDS = 2.0
FULL_WARNING_SECONDS = 3.0


@dataclass(frozen=True)
class Zone:
    kind: str
    values: tuple

    def mask(self, h, w):
        yy, xx = np.ogrid[:h, :w]
        if self.kind == "line":
            x, y, angle, *_ = self.values
            cx, cy = x * w, y * h
            dx, dy = math.cos(angle), math.sin(angle)
            across = (xx - cx) * dy - (yy - cy) * dx
            # Infinite screen-space stripe, clipped only by the viewport edges.
            return np.abs(across) <= max(2, h * 0.012)
        if self.kind == "circle":
            x, y = self.values
            return (xx - x * w) ** 2 + (yy - y * h) ** 2 <= (h * 0.105) ** 2
        if self.kind == "half":
            (side,) = self.values
            if side == "left":
                return np.broadcast_to(xx < w / 2, (h, w))
            if side == "right":
                return np.broadcast_to(xx >= w / 2, (h, w))
            if side == "top":
                return np.broadcast_to(yy < h / 2, (h, w))
            return np.broadcast_to(yy >= h / 2, (h, w))
        return np.ones((h, w), dtype=bool)


def random_zone(rng, difficulty=MEDIUM):
    kind = rng.choice(
        ("line", "circle") if difficulty == EASY else ("line", "circle", "half", "full")
    )
    if kind == "line":
        return Zone(
            kind,
            (
                rng.uniform(0.12, 0.88),
                rng.uniform(0.12, 0.88),
                rng.choice((0, math.pi / 2, math.pi / 4, -math.pi / 4)),
            ),
        )
    if kind == "circle":
        return Zone(kind, (rng.uniform(0.12, 0.88), rng.uniform(0.12, 0.88)))
    if kind == "half":
        return Zone(kind, (rng.choice(("left", "right", "top", "bottom")),))
    return Zone("full", ())


def overlap_score(person_mask, zone_mask, sprite_alpha=None):
    """Game points for the visible decal and aggregate silhouette overlap."""
    zone = np.asarray(zone_mask, dtype=bool)
    if sprite_alpha is not None:
        decal = np.asarray(sprite_alpha)
        if decal.shape == zone.shape and np.any((decal >= 128) & zone):
            return 10
    visible = np.asarray(person_mask) > 0.65
    zone = np.asarray(zone_mask, dtype=bool)
    if visible.shape != zone.shape:
        raise ValueError("Mask dimensions differ")
    total = int(visible.sum())
    if total == 0:
        return 0
    overlap = int((visible & zone).sum())
    if overlap == 0:
        return 0
    fraction = overlap / total
    return 3 if fraction >= 0.08 else 1


class ArcadeHazards:
    def __init__(self, now, rng=None, difficulty=MEDIUM):
        self.rng = rng if rng is not None else random.Random()
        self.difficulty = difficulty
        self.reset(now)

    def next_delay(self):
        return self.rng.uniform(*ATTACK_INTERVALS[self.difficulty])

    def reset(self, now):
        self.hp = MAX_HP
        self.zone = None
        self.warning_end = None
        self.warning_start = None
        self.reflected = False
        self.animation_start = None
        self.next_at = now + self.next_delay()
        self.result = ""
        self.result_until = 0.0
        self._zone_cache = None
        self._zone_cache_key = None
        self.paused = False
        self.suppressed_until = now
        self.brain = SlashBrain() if self.difficulty != EASY else None
        self.counter_until = 0.0
        self.counter_reason = None
        self.rapid = False

    def counter_for_slash(self, kind, now, immune):
        if self.brain is None or self.hp <= 0 or now < self.suppressed_until:
            return False
        prediction = self.brain.observe(kind)
        adapted = self.difficulty == HARD and kind in immune
        if not adapted and prediction != kind:
            return False
        self.hp = max(0, self.hp - COUNTER_DAMAGE)
        self.counter_reason = "adapted_counter" if adapted else "predicted_counter"
        self.counter_until = now + 1.0
        return True

    def suppress(self, now, duration):
        """Cancel the current arcade warning and temporarily stop new ones."""
        self.suppressed_until = max(self.suppressed_until, now + duration)
        self.counter_until = 0.0
        self.zone = None
        self.warning_end = self.warning_start = self.animation_start = None
        self.reflected = False
        self.next_at = None
        self.result = ""
        self.result_until = 0.0

    def enable_rapid(self, now):
        """Start the accelerated sequence; repeat commands do not restart it."""
        if self.rapid:
            return
        self.rapid = True
        self.zone = None
        self.warning_start = self.warning_end = self.animation_start = None
        self.next_at = now
        self.reflected = False

    def _start_warning(self, now):
        self.zone = random_zone(self.rng, self.difficulty)
        self.warning_start = now
        duration = (
            1.0
            if self.rapid
            else (FULL_WARNING_SECONDS if self.zone.kind == "full" else WARNING_SECONDS)
        )
        self.warning_end = now + duration
        self.reflected = False
        self.next_at = None

    def mask(self, h, w):
        key = self.zone, h, w
        if key != self._zone_cache_key:
            self._zone_cache = self.zone.mask(h, w)
            self._zone_cache_key = key
        return self._zone_cache

    def record_slash(self, stamp):
        if (
            self.zone is not None
            and self.zone.kind == "full"
            and self.warning_start is not None
            and self.warning_start <= stamp <= self.warning_end
            and not self.paused
        ):
            self.reflected = True
            return True
        return False

    def update(
        self,
        now,
        *,
        playing=True,
        visible=True,
        mask_provider=None,
        sample_time=None,
        sprite_alpha=None,
        on_hit=None,
        on_resolve=None,
    ):
        # Don't count an unseen challenge during a white screen or end-of-round.
        if not playing or not visible or self.paused or now < self.suppressed_until:
            self.zone = None
            self.warning_end = self.animation_start = None
            self.warning_start = None
            self.reflected = False
            self.next_at = None
            self.result = ""
            return
        if self.next_at is None and self.animation_start is None and self.zone is None:
            self.next_at = now if self.rapid else now + self.next_delay()
        if self.rapid and self.animation_start is not None and now >= self.animation_start + 0.8:
            self.animation_start = None
        if self.animation_start is not None and not self.rapid:
            if now >= self.animation_start + 0.8:
                self.animation_start = None
                self.next_at = now + self.next_delay()
            else:
                return
        if self.zone is not None:
            if now < self.warning_end or (
                sample_time is not None and sample_time < self.warning_end
            ):
                return
            # Resolve exactly once, from the unmodified camera segmentation.
            if self.reflected:
                self.result = "Отразил"
            else:
                if on_resolve is not None:
                    on_resolve(self.zone)
                mask = mask_provider() if mask_provider is not None else None
                if mask is None and sprite_alpha is None:
                    self.result = "Нет данных камеры"
                else:
                    if mask is None:
                        mask = np.zeros_like(sprite_alpha)
                    damage = overlap_score(mask, self.mask(*mask.shape[:2]), sprite_alpha)
                    self.hp = max(0, self.hp - damage)
                    self.result = "Уклонился" if not damage else f"−{damage} HP"
                    if damage and on_hit is not None:
                        on_hit(self.zone, mask, now)
            self.result_until = now + 1.5
            self.zone = None
            self.warning_end = None
            self.warning_start = None
            self.reflected = False
            self.animation_start = now
            self.next_at = None
            if self.rapid:
                self._start_warning(now)
            return
        if self.next_at is not None and now >= self.next_at:
            self._start_warning(now)

    def frame_index(self, now):
        if self.animation_start is None:
            return 0
        return min(15, max(0, int((now - self.animation_start) * 20)))

    def draw(self, frame, now, lang="ru"):
        from localization import draw_label, tr

        h, w = frame.shape[:2]
        if self.zone is not None:
            mask = self.mask(h, w)
            pixels = frame[mask].astype(np.float32)
            frame[mask] = np.rint(0.60 * pixels + 0.40 * np.array((0, 0, 255))).astype(np.uint8)
        counter_active = now < self.counter_until
        if counter_active:
            frame[:] = np.rint(0.7 * frame + 0.3 * np.array((0, 0, 255))).astype(np.uint8)

        # Cached glyph bitmaps are composited only in their tiny rectangles.
        # Avoid converting/copying the entire webcam image through Pillow.
        draw_label(
            frame,
            f'{tr(lang,"hp")}: {self.hp}/{MAX_HP}',
            y=0.95,
            color=(255, 255, 255),
            left=True,
            size_ratio=0.047,
        )
        if self.paused:
            draw_label(frame, tr(lang, "pause"), y=0.25, color=(255, 255, 255), size_ratio=0.047)
        if counter_active:
            from menu_data import menu_text

            draw_label(
                frame,
                menu_text(lang, self.counter_reason) + f" −{COUNTER_DAMAGE} HP",
                y=0.25,
                color=(255, 255, 255),
                size_ratio=0.033,
            )
        elif now < self.result_until and self.result:
            labels = {
                "Уклонился": "dodge",
                "Отразил": "reflected",
                "Нет данных камеры": "no_camera",
            }
            result = (
                tr(lang, labels[self.result])
                if self.result in labels
                else self.result.replace("HP", tr(lang, "hp"))
            )
            draw_label(frame, result, y=0.25, color=(180, 225, 255), size_ratio=0.065)
        return frame
