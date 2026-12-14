"""Camera-controlled directional AR labels; no hand-shape requirement."""

from collections import deque
import math
import time
from game_config import SLASH_STRICTNESS
from game_mode import CLASSIC, FULL_BODY


def gesture_coordinates(pose_result):
    """Body-local coordinates for a virtual pointer gesture, invariant to body translation/scale."""
    import numpy as np

    pose = getattr(pose_result, "pose_landmarks", None)
    if pose is None:
        return {}
    image_lm = pose.landmark
    world = getattr(pose_result, "pose_world_landmarks", None)
    lm = world.landmark if world is not None else image_lm

    def visible(i):
        return image_lm[i].visibility >= 0.5

    if not all(visible(i) for i in (11, 12, 23, 24)):
        return {}

    def p(i):
        q = lm[i]
        return np.array((-q.x, q.y, q.z if world is not None else 0.0), dtype=float)

    left, right = p(11), p(12)
    shoulder = (left + right) / 2
    hip = (p(23) + p(24)) / 2
    horizontal = right - left
    scale = np.linalg.norm(horizontal)
    if not np.isfinite(scale) or scale < 0.025:
        return {}
    horizontal /= scale
    vertical = hip - shoulder
    vertical -= horizontal * np.dot(vertical, horizontal)
    length = np.linalg.norm(vertical)
    if not np.isfinite(length) or length < 0.025:
        return {}
    vertical /= length
    result = {}
    for side, s, e, w in (("Left", 11, 13, 15), ("Right", 12, 14, 16)):
        if not (visible(e) and visible(w)):
            continue
        v = 0.3 * p(e) + 0.7 * p(w) - p(s)
        if np.isfinite(v).all():
            result[side] = (float(v @ horizontal / scale), float(v @ vertical / length))
    return result


def direction(dx, dy):
    if abs(dx) >= 1.8 * abs(dy):
        return "HORIZONTAL SLASH"
    if abs(dy) >= 1.8 * abs(dx):
        return "VERTICAL SLASH"
    return "RIGHT DIAGONAL SLASH" if dx * dy < 0 else "LEFT DIAGONAL SLASH"


class MotionSlash:
    def __init__(self):
        self.history = {}
        self.last_event = {}
        self.label = ""
        self.label_until = 0
        self.previous = None
        self.arms = {}
        self.last_time = None
        self.events = []

    def reset(self):
        self.history.clear()
        self.previous = None
        self.arms.clear()
        self.last_time = None
        self.label_until = 0
        self.events.clear()

    def observe(self, side, position, now, scale):
        """Positions are screen coordinates relative to the torso."""
        samples = self.history.setdefault(side, deque())
        if samples and (now <= samples[-1][0] or now - samples[-1][0] > 0.28):
            samples.clear()
        samples.append((now, *position))
        while samples and now - samples[0][0] > 0.42:
            samples.popleft()
        if len(samples) < 3 or now - self.last_event.get(side, -math.inf) < 0.55:
            return False
        t, x, y = samples[0]
        dx, dy = position[0] - x, position[1] - y
        travel = math.hypot(dx, dy)
        path = sum(math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(samples, list(samples)[1:]))
        dt = now - t
        if (
            dt < 0.055
            or travel < SLASH_STRICTNESS * max(0.05, 0.35 * scale)
            or travel / dt < SLASH_STRICTNESS * max(0.28, 1.7 * scale)
            or travel < 0.78 * path
        ):
            return False
        self.label = direction(dx, dy)
        self.events.append((self.label, now))
        self.label_until = now + 1.2
        self.last_event[side] = now
        samples.clear()
        return True

    def consume_events(self):
        events, self.events = self.events, []
        return events

    @staticmethod
    def flow(previous, current, elbow, wrist, scale):
        """Locally track texture near a known forearm using forward/backward LK."""
        import cv2
        import numpy as np

        h, w = previous.shape
        mask = np.zeros_like(previous)
        a, b = tuple(int(v * w) for v in elbow), tuple(int(v * w) for v in wrist)
        cv2.line(mask, a, b, 255, max(9, int(0.32 * scale * w)))
        pts = cv2.goodFeaturesToTrack(previous, 35, 0.015, 4, mask=mask)
        if pts is None or len(pts) < 4:
            return None
        options = dict(winSize=(25, 25), maxLevel=3)
        nxt, ok, _ = cv2.calcOpticalFlowPyrLK(previous, current, pts, None, **options)
        if nxt is None or ok is None:
            return None
        back, back_ok, _ = cv2.calcOpticalFlowPyrLK(current, previous, nxt, None, **options)
        if back is None or back_ok is None:
            return None
        good = (
            (ok.ravel() == 1)
            & (back_ok.ravel() == 1)
            & (np.linalg.norm((back - pts).reshape(-1, 2), axis=1) < 2.5)
        )
        delta = (nxt - pts).reshape(-1, 2)[good]
        if len(delta) < 4:
            return None
        median = np.median(delta, axis=0)
        residual = np.linalg.norm(delta - median, axis=1)
        coherent = residual <= max(3.0, 0.45 * np.linalg.norm(median))
        if coherent.sum() < 4 or coherent.mean() < 0.60:
            return None
        return tuple(np.median(delta[coherent], axis=0) / w)

    def update(self, frame, pose_result, now=None, *, mode=CLASSIC):
        now = time.monotonic() if now is None else now
        if mode == FULL_BODY:
            coords = gesture_coordinates(pose_result)
            for side in ("Left", "Right"):
                if side in coords:
                    self.observe(side, coords[side], now, 1.0)
                else:
                    self.history.pop(side, None)
            return
        import cv2

        h, w = frame.shape[:2]
        small = cv2.resize(frame, (320, max(1, round(h * 320 / w))))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        if self.last_time is not None and (
            now - self.last_time > 0.28
            or now <= self.last_time
            or self.previous.shape != gray.shape
        ):
            self.reset()
        landmarks = getattr(pose_result, "pose_landmarks", None)
        lm = landmarks.landmark if landmarks else None

        def point(i):
            return (1 - lm[i].x, lm[i].y * h / w)

        def visible(i):
            return lm is not None and lm[i].visibility >= 0.45

        torso = None
        if visible(11) and visible(12):
            a, b = point(11), point(12)
            torso = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            scale = math.dist(a, b)
            if scale < 0.035:
                torso = None
        for side, eidx, widx in (("Left", 13, 15), ("Right", 14, 16)):
            old = self.arms.get(side)
            if torso is not None and visible(eidx) and visible(widx):
                elbow, wrist = point(eidx), point(widx)
                center = tuple(0.3 * a + 0.7 * b for a, b in zip(elbow, wrist))
                stamp = now
            elif old and self.previous is not None and now - old[4] <= 0.25 and torso is not None:
                e, r, center, _, stamp = old
                delta = self.flow(self.previous, gray, e, r, scale)
                if delta is None:
                    self.history.pop(side, None)
                    self.arms.pop(side, None)
                    continue
                elbow, wrist, center = [
                    tuple(a + b for a, b in zip(p, delta)) for p in (e, r, center)
                ]
            else:
                self.history.pop(side, None)
                self.arms.pop(side, None)
                continue
            self.arms[side] = (elbow, wrist, center, torso, stamp)
            self.observe(side, tuple(a - b for a, b in zip(center, torso)), now, scale)
        self.previous = gray
        self.last_time = now

    def draw(self, frame, now=None, lang="en"):
        now = time.monotonic() if now is None else now
        if now >= self.label_until:
            return frame
        from localization import draw_label, label_text

        draw_label(frame, label_text(lang, self.label), color=(55, 55, 255))
        return frame
