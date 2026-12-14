import cv2
import mediapipe as mp
import numpy as np
import math
import time
from game_mode import CLASSIC, FULL_BODY
from virtual_gestures import palms_near


class SukunaGesture:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_segmentation = mp.solutions.selfie_segmentation

        self.hands = self.mp_hands.Hands(
            max_num_hands=2, min_detection_confidence=0.6, min_tracking_confidence=0.55
        )

        self.segmentor = self.mp_segmentation.SelfieSegmentation(model_selection=0)

        self.blur_end_time = 0
        self.BLUR_DURATION = 20
        self.last_mask = None
        self._mask_time = 0

    def get_palm_normal(self, world_landmarks, handedness_label):
        wrist = np.array([world_landmarks[0].x, world_landmarks[0].y, world_landmarks[0].z])
        index_mcp = np.array([world_landmarks[5].x, world_landmarks[5].y, world_landmarks[5].z])
        pinky_mcp = np.array([world_landmarks[17].x, world_landmarks[17].y, world_landmarks[17].z])

        vec_index = index_mcp - wrist
        vec_pinky = pinky_mcp - wrist

        if handedness_label == "Left":
            normal = np.cross(vec_index, vec_pinky)
        else:
            normal = np.cross(vec_pinky, vec_index)

        norm = np.linalg.norm(normal)
        if norm == 0:
            return np.array([0, 0, 0])
        return normal / norm

    def check_sign(self, hand_results, w, h, *, mode=CLASSIC, pose_result=None):
        if mode == FULL_BODY:
            return palms_near(hand_results, pose_result, w, h)
        if not hand_results.multi_hand_landmarks or len(hand_results.multi_hand_landmarks) < 2:
            return False

        valid_hands = 0
        hand_positions = []

        for i, hand_landmarks in enumerate(hand_results.multi_hand_landmarks):
            landmarks = hand_landmarks.landmark

            ring_up = landmarks[16].y < landmarks[14].y
            pinky_down = landmarks[20].y > landmarks[18].y

            is_rotated_correctly = True
            if hand_results.multi_hand_world_landmarks and i < len(
                hand_results.multi_hand_world_landmarks
            ):
                world_landmarks = hand_results.multi_hand_world_landmarks[i].landmark
                handedness_label = hand_results.multi_handedness[i].classification[0].label
                normal = self.get_palm_normal(world_landmarks, handedness_label)

                if abs(normal[2]) > 0.8:
                    is_rotated_correctly = False

            if ring_up and pinky_down and is_rotated_correctly:
                valid_hands += 1

            cx, cy = int(landmarks[0].x * w), int(landmarks[0].y * h)
            hand_positions.append((cx, cy))

        if valid_hands == 2:
            dist = math.dist(hand_positions[0], hand_positions[1])
            if dist < (w * 0.45):
                return True

        return False

    def process(
        self,
        frame,
        hand_results=None,
        *,
        raw_frame=None,
        lang="en",
        preview_tint=True,
        render_blur=True,
        mode=CLASSIC,
        pose_result=None,
        now=None,
    ):
        now = time.monotonic() if now is None else now
        h, w, c = frame.shape
        rgb_frame = cv2.cvtColor(frame if raw_frame is None else raw_frame, cv2.COLOR_BGR2RGB)

        if hand_results is None:
            hand_results = self.hands.process(rgb_frame)
        is_sukuna = False

        if hand_results.multi_hand_landmarks or mode == FULL_BODY:
            is_sukuna = self.check_sign(hand_results, w, h, mode=mode, pose_result=pose_result)

        if is_sukuna:
            self.blur_end_time = now + self.BLUR_DURATION

        is_blur_active = now < self.blur_end_time

        if is_blur_active:
            # Сегментация только при активном эффекте, до 12 раз в секунду.
            if (
                not render_blur
                or self.last_mask is None
                or self.last_mask.shape != (h, w)
                or now - self._mask_time >= 0.08
            ):
                self.last_mask = self.segmentor.process(rgb_frame).segmentation_mask
                self._mask_time = now
            mask = self.last_mask
            if not render_blur:
                return frame

            from domain_scene import clean_silhouette
            from domain_preview import compose_preview

            if mask is None:
                mask = np.zeros((h, w), dtype=np.float32)
            mask = clean_silhouette(mask)

            if preview_tint:
                return compose_preview(frame, np.zeros_like(frame), mask, tint=True)

            # УСИЛЕНИЕ РАЗМЫТИЯ: ядро увеличено с 41 до 101
            small = cv2.resize(frame, (max(1, w // 3), max(1, h // 3)))
            blurred_frame = cv2.resize(cv2.GaussianBlur(small, (35, 35), 0), (w, h))

            final_frame = compose_preview(frame, blurred_frame, mask, tint=preview_tint)

            # ТЕКСТ УДАЛЕН (строки с cv2.putText закомментированы или удалены)

        else:
            final_frame = frame
            # Оставляем только белую подсказку вверху экрана, когда размытие неактивно
            from localization import draw_label, tr

            draw_label(
                final_frame,
                tr(lang, "sign_full" if mode == FULL_BODY else "sign"),
                y=0.055,
                color=(255, 255, 255),
                left=True,
                size_ratio=0.036,
            )

        return final_frame
