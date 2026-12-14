"""Виртуальный жест «ПОРЕЗ» для Sukuna AR.

Самостоятельный запуск: python slash_module.py
Зависимости те же, что у исходного проекта.

Интеграция: положить файл рядом с main.py, создать SlashGesture().
В цикле сразу после cv2.flip вызвать slash.update(frame).
Перед cv2.imshow (после всех оверлеев) вызвать slash.draw(frame).
При завершении вызвать slash.close().

Если доступны результаты существующего MediaPipe Hands, их можно передать
как slash.update(frame, hand_results), не запуская повторное распознавание.
"""

from collections import deque
import math
import time


def _distance(a, b):
    return math.dist(a, b)


def _angle(a, b, c):
    ab = tuple(x - y for x, y in zip(a, b))
    cb = tuple(x - y for x, y in zip(c, b))
    den = math.sqrt(sum(x * x for x in ab) * sum(x * x for x in cb))
    if den < 1e-9:
        return 0.0
    cosine = sum(x * y for x, y in zip(ab, cb)) / den
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


class SlashGesture:
    """Отслеживает экранный взмах открытой ладонью для AR-эффекта."""

    def __init__(
        self, *, display_seconds=1.2, cooldown=0.55, min_travel=0.12, min_speed=0.65, window=0.30
    ):
        self.display_seconds = display_seconds
        self.cooldown = cooldown
        self.min_travel = min_travel
        self.min_speed = min_speed
        self.window = window
        self.history = {}
        self.last_event = {}
        self.label_until = 0.0
        self.last_hand = None
        self._hands = None

    @staticmethod
    def _flat_hand(points):
        if len(points) != 21 or not all(math.isfinite(v) for p in points for v in p):
            return False
        if SlashGesture._edge_hand(points):
            return True
        palm_width = _distance(points[5], points[17])
        if palm_width < 1e-6:
            return False
        # Указательный, средний, безымянный и мизинец вытянуты.
        for mcp in (5, 9, 13, 17):
            if _angle(points[mcp], points[mcp + 1], points[mcp + 2]) < 150:
                return False
            if _angle(points[mcp + 1], points[mcp + 2], points[mcp + 3]) < 150:
                return False
        # Соседние пальцы не должны быть сильно разведены.
        if any(
            _distance(points[a], points[b]) > 0.68 * palm_width
            for a, b in ((8, 12), (12, 16), (16, 20))
        ):
            return False
        # Большой палец не должен быть широко отведён.
        return _distance(points[4], points[5]) < 0.95 * palm_width

    @staticmethod
    def _edge_hand(p):
        """Ребро кисти: соседние пальцы могут перекрываться в проекции."""
        axis = tuple(a - b for a, b in zip(p[17], p[0]))
        width = tuple(a - b for a, b in zip(p[5], p[17]))
        span = math.sqrt(sum(v * v for v in width))
        length = math.hypot(*axis[:2])
        if length < 0.015:
            return False
        normal = (
            axis[1] * width[2] - axis[2] * width[1],
            axis[2] * width[0] - axis[0] * width[2],
            axis[0] * width[1] - axis[1] * width[0],
        )
        norm = math.sqrt(sum(v * v for v in normal))
        projected = math.hypot(*width[:2])
        edge = (norm > 1e-8 and abs(normal[2]) / norm < 0.55) or projected < 0.35 * length
        if not edge:
            return False
        # Мизинец — основной видимый ориентир. Проверяем, что это не кулак.
        if (
            _angle(p[17], p[18], p[19]) < 145
            or _angle(p[18], p[19], p[20]) < 145
            or _distance(p[17], p[20]) < 0.55 * length
            or _distance(p[0], p[20]) < 1.35 * length
        ):
            return False
        # Скрытые пальцы не обязаны иметь достоверные углы, но не должны быть широко разведены.
        return all(_distance(p[i][:2], p[20][:2]) < 0.85 * length for i in (8, 12, 16))

    def observe(self, hand, points, now):
        """Обновляет историю одной руки. points: 21 точка (x, y, z).

        Координаты в единицах ширины кадра; x и y имеют одинаковый масштаб.
        Возвращает True только в момент активации виртуального эффекта.
        """
        if not self._flat_hand(points):
            self.history.pop(hand, None)
            return False
        # Движение основания ладони (а не кончиков пальцев) по экрану.
        x, y = points[0][:2]
        samples = self.history.setdefault(hand, deque())
        if samples and (now <= samples[-1][0] or now - samples[-1][0] > 0.15):
            samples.clear()
        samples.append((now, x, y))
        while samples and now - samples[0][0] > self.window:
            samples.popleft()
        if len(samples) < 3 or now - self.last_event.get(hand, -math.inf) < self.cooldown:
            return False
        t0, x0, y0 = samples[0]
        dt = now - t0
        dx, dy = x - x0, y - y0
        path_x = sum(abs(b[1] - a[1]) for a, b in zip(samples, list(samples)[1:]))
        path_y = sum(abs(b[2] - a[2]) for a, b in zip(samples, list(samples)[1:]))
        if (
            dt >= 0.05
            and abs(dx) >= self.min_travel
            and abs(dx) / dt >= self.min_speed
            and abs(dx) >= 1.5 * abs(dy)
            and abs(dx) >= 1.3 * path_y
            and abs(dx) >= 0.75 * path_x
        ):
            self.last_event[hand] = now
            self.last_hand = hand
            self.label_until = now + self.display_seconds
            samples.clear()
            return True
        return False

    def update(self, frame, hand_results=None, now=None):
        """Распознаёт жест на исходном зеркальном кадре BGR."""
        import cv2

        now = time.monotonic() if now is None else now
        if hand_results is None:
            if self._hands is None:
                import mediapipe as mp

                self._hands = mp.solutions.hands.Hands(
                    max_num_hands=2, min_detection_confidence=0.6, min_tracking_confidence=0.6
                )
            hand_results = self._hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        h, w = frame.shape[:2]
        seen = set()
        activated = []
        for landmarks, handedness in zip(
            hand_results.multi_hand_landmarks or [], hand_results.multi_handedness or []
        ):
            hand = handedness.classification[0].label
            seen.add(hand)
            points = [(p.x, p.y * h / w, p.z) for p in landmarks.landmark]
            if self.observe(hand, points, now):
                activated.append(hand)
        for hand in set(self.history) - seen:
            self.history.pop(hand, None)
        return activated

    def draw(self, frame, now=None, english=True):
        """Выводит кириллицу без установки стороннего шрифта."""
        import cv2

        now = time.monotonic() if now is None else now
        if now >= self.label_until:
            return frame
        if english:
            label = "SLASH"
            scale = max(0.65, min(1.4, frame.shape[1] / 650))
            (width, height), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_DUPLEX, scale, 2)
            origin = ((frame.shape[1] - width) // 2, max(height + 10, int(frame.shape[0] * 0.13)))
            cv2.putText(
                frame, label, origin, cv2.FONT_HERSHEY_DUPLEX, scale, (0, 0, 0), 5, cv2.LINE_AA
            )
            cv2.putText(
                frame, label, origin, cv2.FONT_HERSHEY_DUPLEX, scale, (55, 55, 255), 2, cv2.LINE_AA
            )
            return frame
        # Векторные контуры букв П О Р Е З (OpenCV Hershey не знает кириллицу).
        glyphs = [
            [[(0, 10), (0, 0), (6, 0), (6, 10)]],
            [[(1, 0), (5, 0), (6, 1), (6, 9), (5, 10), (1, 10), (0, 9), (0, 1), (1, 0)]],
            [[(0, 10), (0, 0), (5, 0), (6, 1), (6, 4), (5, 5), (0, 5)]],
            [[(6, 0), (0, 0), (0, 10), (6, 10)], [(0, 5), (5, 5)]],
            [
                [(0, 0), (5, 0), (6, 1), (6, 4), (4, 5), (6, 6), (6, 9), (5, 10), (0, 10)],
                [(2, 5), (4, 5)],
            ],
        ]
        h, w = frame.shape[:2]
        scale = max(2, min(8, w // 100, h // 65))
        x0 = (w - 38 * scale) // 2
        y0 = max(8, h // 12)
        for thickness, color in ((scale + 3, (0, 0, 0)), (scale, (55, 55, 255))):
            for i, glyph in enumerate(glyphs):
                for line in glyph:
                    coords = [(x0 + (8 * i + x) * scale, y0 + y * scale) for x, y in line]
                    for a, b in zip(coords, coords[1:]):
                        cv2.line(frame, a, b, color, thickness, cv2.LINE_AA)
        return frame

    def close(self):
        if self._hands is not None:
            self._hands.close()
            self._hands = None


def main():
    import cv2

    cap = cv2.VideoCapture(0)
    slash = SlashGesture()
    try:
        if not cap.isOpened():
            raise RuntimeError("Не удалось открыть камеру")
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            slash.update(frame)
            slash.draw(frame)
            cv2.imshow("Sukuna AR - Slash", frame)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                break
    finally:
        slash.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
