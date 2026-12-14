"""Ashura Arrow — виртуальный эффект, управляемый голосом и камерой."""

import math
import time
from game_mode import CLASSIC, FULL_BODY


def distance(a, b):
    return math.dist(a, b)


def midpoint(a, b):
    return tuple((x + y) / 2 for x, y in zip(a, b))


def curled(p, base):
    return distance(p[base + 3], p[0]) < distance(p[base + 1], p[0]) * 1.12


def extended(p, base):
    return distance(p[base + 3], p[base]) > 0.76 * sum(
        distance(p[i], p[i + 1]) for i in range(base, base + 3)
    )


def palm_facing_camera(p, hand):
    """Открытая ладонь на зеркальном кадре, не тыльная сторона кисти."""
    if hand not in ("Left", "Right") or len(p) != 21:
        return False
    if not all(
        extended(p, i) and distance(p[i + 3], p[0]) > distance(p[i + 1], p[0])
        for i in (5, 9, 13, 17)
    ):
        return False
    a = tuple(v - w for v, w in zip(p[5], p[0]))
    b = tuple(v - w for v, w in zip(p[17], p[0]))
    cross = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    norm = math.sqrt(sum(v * v for v in cross))
    if norm < 1e-9:
        return False
    # Handedness MediaPipe рассчитан для зеркального входа.
    facing = cross[2] / norm * (1 if hand == "Right" else -1)
    return facing > 0.65


def fire_palm(frame, points, now):
    """Полупрозрачный анимированный огонь в пределах силуэта одной кисти.

    points в единицах ширины кадра. Рисуем в локальной области, чтобы
    уменьшить нагрузку и не закрашивать пространство между пальцами.
    """
    import numpy as np

    h, w = frame.shape[:2]
    p = np.asarray(points, dtype=np.float32)[:, :2] * w
    if not np.isfinite(p).all():
        return
    width = float(np.linalg.norm(p[5] - p[17]))
    if width < 4:
        return
    side = (p[17] - p[5]) / width
    palm = np.array(
        [
            p[0] - 0.36 * width * side,
            p[1],
            p[2],
            p[5],
            p[9],
            p[13],
            p[17],
            p[0] + 0.36 * width * side,
        ]
    )
    contour = np.concatenate((p, palm))
    pad = 0.20 * width + 2
    x0, y0 = np.maximum(0, np.floor(contour.min(axis=0) - pad)).astype(int)
    x1, y1 = np.minimum((w, h), np.ceil(contour.max(axis=0) + pad)).astype(int)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    shape = (y1 - y0, x1 - x0)
    mask = np.zeros(shape, np.float32)
    inside = np.zeros(shape, bool)

    def capsule(a, b, r0, r1):
        delta = b - a
        denom = float(delta @ delta)
        t = np.clip(((xx - a[0]) * delta[0] + (yy - a[1]) * delta[1]) / max(denom, 1e-6), 0, 1)
        d = np.sqrt((xx - a[0] - t * delta[0]) ** 2 + (yy - a[1] - t * delta[1]) ** 2)
        radius = r0 + (r1 - r0) * t
        np.maximum(mask, np.clip(radius + 1 - d, 0, 1), out=mask)

    # Заполняем ладонь, затем округляем её контур.
    for a, b in zip(palm, np.roll(palm, -1, axis=0)):
        if abs(float(b[1] - a[1])) > 1e-6:
            inside ^= ((a[1] > yy) != (b[1] > yy)) & (
                xx < (b[0] - a[0]) * (yy - a[1]) / (b[1] - a[1]) + a[0]
            )
        capsule(a, b, 0.065 * width, 0.065 * width)
    mask[inside] = 1
    # Отдельные пальцы: переход от широкой фаланги к закруглённому кончику.
    for start in (1, 5, 9, 13, 17):
        radii = (0.145, 0.125, 0.105, 0.080) if start == 1 else (0.125, 0.105, 0.090, 0.075)
        for j in range(3):
            capsule(p[start + j], p[start + j + 1], width * radii[j], width * radii[j + 1])

    # Цветовая шкала: красный -> оранжевый -> золотой -> светло-жёлтый.
    center = (p[0] + p[5] + p[9] + p[13] + p[17]) / 5
    axis = p[9] - p[0]
    axis /= max(float(np.linalg.norm(axis)), 1e-6)
    along = ((xx - center[0]) * axis[0] + (yy - center[1]) * axis[1]) / width
    across = ((xx - center[0]) * side[0] + (yy - center[1]) * side[1]) / width
    heat = np.clip(
        0.72
        - 0.18 * along
        - 0.43 * np.abs(across)
        + 0.17 * np.sin(7 * across + 4 * along - 6 * now)
        + 0.09 * np.sin(11 * along - 9 * now),
        0,
        1,
    )
    stops = (0, 0.30, 0.65, 1)
    # BGR, поскольку основной кадр OpenCV.
    palette = ((8, 15, 180), (0, 65, 255), (0, 185, 255), (125, 249, 255))
    color = np.stack([np.interp(heat, stops, [c[i] for c in palette]) for i in range(3)], axis=-1)
    alpha = (mask * (0.72 + 0.16 * heat))[..., None]
    roi = frame[y0:y1, x0:x1]
    roi[:] = np.clip(roi * (1 - alpha) + color * alpha, 0, 255).astype(np.uint8)


def left_shape(p):
    # Большой палец вниз, указательный и средний раскрыты,
    # безымянный и мизинец согнуты. Разводить два пальца не обязательно.
    if len(p) != 21 or not all(math.isfinite(v) for point in p for v in point):
        return False
    return (
        p[4][1] > p[2][1]
        and all(extended(p, base) and not curled(p, base) for base in (5, 9))
        and curled(p, 13)
        and curled(p, 17)
    )


def right_shape(p):
    # Указательный и безымянный вытянуты, остальные пальцы согнуты.
    palm_width = distance(p[5], p[17])
    return (
        extended(p, 5)
        and extended(p, 13)
        and curled(p, 9)
        and curled(p, 17)
        and distance(p[8], p[16]) < 1.15 * palm_width
    )


def torso_turned(left, right):
    """Около 20° и больше; небольшой допуск на погрешность Pose."""
    span = distance(left, right)
    return span >= 0.035 and abs(left[2] - right[2]) / span >= math.sin(math.radians(20)) - 0.04


def right_near_face(nose, shoulders, pose_wrist, visibility, hand, require_shape=True):
    """Выбираем наблюдаемое положение кисти, даже если пальцы перекрыты лицом."""
    limit = 0.70 * shoulders
    pose_near = visibility >= 0.20 and distance(pose_wrist[:2], nose[:2]) < limit
    if hand is not None:
        center = midpoint(hand[0], hand[9])
        hand_near = min(distance(p[:2], nose[:2]) for p in (hand[0], center, hand[9])) < limit
        if hand_near:
            # В непосредственной близости от лица форма скрытых пальцев ненадёжна.
            overlap = distance(center[:2], nose[:2]) < 0.48 * shoulders
            return hand[0], not require_shape or right_shape(hand) or (overlap and pose_near)
    if pose_near:
        return pose_wrist, not require_shape or hand is None
    if hand is not None:
        return hand[0], False
    return pose_wrist if visibility >= 0.45 else None, False


class AshuraArrow:
    def __init__(self, armed_seconds=20, hold_seconds=0.18, *, sprite=None, flash_seconds=5.0):
        self.armed_seconds = armed_seconds
        self.hold_seconds = hold_seconds
        self.state = "idle"
        self.deadline = 0
        self.pose_since = None
        self.anchor = None
        self.release_since = None
        self.last_valid = None
        self.boosted = False
        self.boost_since = None
        self.boost_last_seen = None
        self.fire_hands = {}
        self._pose = None
        self.sprite = sprite
        self.flash_seconds = flash_seconds
        self.sprite_points = None
        self.ready_since = None

    def arm(self, now=None):
        now = time.monotonic() if now is None else now
        if now < self.deadline and (
            self.state == "shot" or (self.boosted and self.state in ("armed", "ready"))
        ):
            return
        self.state = "armed"
        self.deadline = now + self.armed_seconds
        self.pose_since = self.anchor = self.release_since = self.last_valid = None
        self.boosted = False
        self.boost_since = self.boost_last_seen = None
        self.fire_hands = {}
        self.sprite_points = None
        self.ready_since = None

    def update_fire(self, hands, now):
        """Маски видны только пока обе ладони обращены к камере."""
        active = (
            self.state == "armed"
            and now < self.deadline
            and all(
                side in hands and palm_facing_camera(hands[side], side)
                for side in ("Left", "Right")
            )
        )
        self.fire_hands = {side: hands[side] for side in ("Left", "Right")} if active else {}
        self.observe_boost(now, active)

    def observe_boost(self, now, two_palms):
        """Однократное усиление текущего AR-эффекта."""
        if self.state != "armed" or now >= self.deadline or self.boosted:
            return
        if not two_palms:
            self.boost_since = self.boost_last_seen = None
            return
        # The same validated two-palm observation that enables fire also
        # latches the boost. Frame-rate drops cannot separate the two effects.
        self.boost_since = now
        self.boost_last_seen = now
        self.boosted = True
        self.deadline = now + self.armed_seconds
        self.pose_since = None

    def label(self):
        if self.state == "armed":
            return "BOOST" if self.boosted else "ASHURA ARMED"
        if self.state == "ready":
            return "ASHURA ARROW"
        if self.state == "shot":
            return "ENHANCED SHOT" if self.boosted else "SHOT"
        return None

    def tick(self, now, valid=False, right_relative=None, scale=1.0):
        """Независимый автомат состояния; координаты — в масштабе кадра."""
        if self.state == "idle":
            return
        if now >= self.deadline:
            self.state = "idle"
            self.pose_since = self.anchor = self.release_since = self.last_valid = None
            self.boosted = False
            self.boost_since = self.boost_last_seen = None
            self.fire_hands = {}
            self.sprite_points = None
            self.ready_since = None
            return
        if self.state == "shot":
            return
        if self.state == "armed":
            if not valid or right_relative is None:
                self.pose_since = None
                return
            if self.pose_since is None:
                self.pose_since = now
            if now - self.pose_since >= self.hold_seconds:
                self.state = "ready"
                self.ready_since = now
                self.fire_hands = {}
                self.anchor = right_relative
                self.last_valid = now
                self.deadline = now + 3.0
            return
        if self.state == "ready":
            if right_relative is None:
                self.release_since = None
                if now - self.last_valid > 0.6:
                    self.state = "idle"
                    self.boosted = False
                    self.sprite_points = None
                return
            self.last_valid = now
            if (
                distance(right_relative, self.anchor) > 0.48 * scale
                and math.hypot(*right_relative) > math.hypot(*self.anchor) + 0.08 * scale
            ):
                if self.release_since is None:
                    self.release_since = now
                if now - self.release_since >= 0.07:
                    self.state = "shot"
                    self.deadline = now + self.flash_seconds
                    self.sprite_points = None
            else:
                self.release_since = None

    def process_pose(self, frame, *, rgb_frame=None):
        """Один результат Pose на исходный кадр для обоих AR-режимов."""
        import cv2
        import mediapipe as mp

        if self._pose is None:
            self._pose = mp.solutions.pose.Pose(
                model_complexity=0, min_detection_confidence=0.55, min_tracking_confidence=0.55
            )
        if rgb_frame is None:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pose_input = cv2.flip(rgb_frame, 1)
        pose_input.flags.writeable = False
        return self._pose.process(pose_input)

    def update(self, frame, hand_results=None, now=None, *, pose_result=None, mode=CLASSIC):
        now = time.monotonic() if now is None else now
        self.fire_hands = {}
        if self.state in ("idle", "shot") or now >= self.deadline:
            self.tick(now)
            return
        h, w = frame.shape[:2]
        hands = {}
        if hand_results:
            for landmarks, handedness in zip(
                hand_results.multi_hand_landmarks or [], hand_results.multi_handedness or []
            ):
                label = handedness.classification[0].label
                hands[label] = [(p.x, p.y * h / w, p.z) for p in landmarks.landmark]
        self.update_fire(hands, now)
        result = pose_result if pose_result is not None else self.process_pose(frame)
        if not result.pose_landmarks:
            self.tick(now)
            return
        h, w = frame.shape[:2]
        lm = result.pose_landmarks.landmark

        def point(i):
            p = lm[i]
            return (1 - p.x, p.y * h / w, p.z)

        def visible(*indices):
            return all(lm[i].visibility > 0.45 for i in indices)

        if not visible(0, 11, 12) or (self.state != "ready" and not visible(15)):
            self.tick(now)
            return
        nose, ls, rs, lw, rw = [point(i) for i in (0, 11, 12, 15, 16)]
        shoulders = distance(ls, rs)
        if shoulders < 0.035:
            self.tick(now)
            return
        # Привязка положения руки к лицу, а не абсолютной позиции в кадре.
        right = hands.get("Right")
        wrist, right_ok = right_near_face(
            nose, shoulders, rw, lm[16].visibility, right, require_shape=mode != FULL_BODY
        )
        if wrist is None:
            self.tick(now)
            return
        relative = tuple(a - b for a, b in zip(wrist[:2], nose[:2]))
        left = hands.get("Left")
        left_point = (
            midpoint(left[5], left[9]) if left is not None else (lw if visible(15) else None)
        )
        right_point = midpoint(right[0], right[9]) if right is not None else wrist
        if left_point is not None:
            self.sprite_points = (left_point[:2], right_point[:2])
        elif self.state == "ready" and self.sprite_points is not None:
            self.sprite_points = (self.sprite_points[0], right_point[:2])
        if self.state == "ready":
            self.tick(now, right_relative=relative, scale=shoulders)
            return
        side_on = torso_turned(ls, rs)
        eyes_ok = visible(2, 5)
        if eyes_ok:
            e1, e2 = point(2), point(5)
            eye_span = distance(e1[:2], e2[:2])
            eyes_ok = eye_span > 0.025 and abs(nose[0] - midpoint(e1, e2)[0]) < 0.42 * eye_span
        left_forward = (
            visible(13) and lw[2] < ls[2] - 0.18 * shoulders and distance(lw, ls) > 0.75 * shoulders
        )
        left_ok = mode == FULL_BODY or (left is not None and left_shape(left))
        valid = side_on and (mode == FULL_BODY or eyes_ok) and left_forward and left_ok and right_ok
        self.tick(now, valid, relative, shoulders)

    def apply_lighting(self, frame, now=None):
        from virtual_light import relight, palm_sources, arrow_sources

        now = time.monotonic() if now is None else now
        if self.state == "armed":
            return relight(frame, palm_sources(self.fire_hands, now))
        if self.state == "ready":
            return relight(frame, arrow_sources(self.sprite_points, now))
        return frame

    def draw(self, frame, now=None, lang="en"):
        now = time.monotonic() if now is None else now
        # One constant white overlay, not repeated flashing. No UI over it.
        if self.state == "shot" and now < self.deadline:
            frame[:] = 255
            return frame
        if self.state == "ready" and self.sprite is not None and self.sprite_points is not None:
            self.sprite.draw(frame, *self.sprite_points, now - self.ready_since)
        if self.state == "armed":
            for points in self.fire_hands.values():
                fire_palm(frame, points, now)
        label = self.label()
        if label:
            from localization import draw_label, label_text

            color = (0, 225, 255) if self.boosted else (0, 140, 255)
            draw_label(frame, label_text(lang, label), color=color)
        return frame

    def close(self):
        if self._pose is not None:
            self._pose.close()
            self._pose = None
