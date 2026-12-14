import unittest
import math
from ashura_module import (
    AshuraArrow,
    palm_facing_camera,
    fire_palm,
    torso_turned,
    right_near_face,
    left_shape,
)
from slash_module import SlashGesture
from motion_slash import MotionSlash, direction
from domain_timer import DomainTimer
from arrow_sprite import ArrowSprite, anchor_transform, tapered_inverse, head_scale_at
from virtual_light import relight, palm_sources, arrow_sources, PALM_INTENSITY, ARROW_INTENSITY
from voice_module import match_command
from display_panel import CharacterPanel


def palm(x, y, bent=False):
    points = [(x, y, 0)] * 21
    for i in range(4):
        for j in range(4):
            points[5 + i * 4 + j] = (x + (i - 1.5) * 0.025, y - 0.04 - j * 0.025, 0)
    points[4] = (x - 0.035, y - 0.04, 0)
    if bent:
        points[8] = (x - 0.025, y - 0.04, 0)
    return points


class TestGame(unittest.TestCase):
    def test_mahoraga_panel_matches_camera_height_and_preserves_frame(self):
        import numpy as np

        panel = CharacterPanel()
        for h, w in ((480, 640), (360, 640), (720, 1280)):
            camera = np.full((h, w, 3), (15, 80, 220), dtype=np.uint8)
            left_width = round(panel.image.width * h / panel.image.height)
            display = panel.compose(camera)
            self.assertEqual(display.shape, (h, left_width + w, 3))
            self.assertTrue(np.array_equal(display[:, left_width:], camera))
            self.assertTrue(np.array_equal(display[:, :left_width], panel.panel_at_height(h)))
            self.assertIs(panel.panel_at_height(h), panel.panel_at_height(h))
            # White flash applies to the camera only; the portrait stays intact.
            white = panel.compose(np.full_like(camera, 255))
            self.assertTrue((white[:, left_width:] == 255).all())
            self.assertTrue(np.array_equal(white[:, :left_width], display[:, :left_width]))

    def test_arrow_head_fivefold_tail_unchanged(self):
        import numpy as np

        self.assertEqual(head_scale_at(0.25), 5.0)
        self.assertEqual(head_scale_at(0.85), 1.0)
        self.assertGreater(head_scale_at(0.48), head_scale_at(0.65))
        a, b = np.array([10.0, 40.0]), np.array([110.0, 40.0])
        for left, right in (((20, 100), (220, 130)), ((220, 130), (20, 100))):
            transform = anchor_transform(a, b, left, right)
            # One source point at the head moves to five times its former
            # transverse distance, whereas the tail is unchanged.
            visual = np.array([[35.0, 90.0], [100.0, 50.0], a, b])
            target = visual @ transform[:, :2].T + transform[:, 2]
            recovered = tapered_inverse(target, transform, a, b)
            self.assertTrue(np.allclose(recovered, [[35, 50], [100, 50], a, b]))

    def test_palm_light_power_fivefold(self):
        import numpy as np

        self.assertAlmostEqual(PALM_INTENSITY, 0.48 * 5)
        self.assertAlmostEqual(ARROW_INTENSITY, 0.58)
        source = palm_sources({"Left": palm(0.5, 0.4)}, 0)[0]
        self.assertAlmostEqual(source[3], 2.4)
        old = np.full((240, 320, 3), 90, np.uint8)
        new = old.copy()
        relight(old, [(*source[:3], source[3] / 5)])
        relight(new, [source])
        self.assertGreater(int(new[122, 160, 2]) - 90, 2 * (int(old[122, 160, 2]) - 90))
        self.assertGreater(new[122, 160, 2], new[122, 160, 0])
        self.assertEqual(new[0, 0, 2], 90)

    def test_arrow_light_warm_local_and_textured(self):
        import numpy as np

        frame = np.full((240, 320, 3), 90, np.uint8)
        frame[120, 160] = 125
        result = frame.copy()
        relight(result, arrow_sources(((0.20, 0.375), (0.80, 0.375)), 0))
        self.assertGreater(int(result[120, 159, 2]), 90)
        self.assertGreater(result[120, 159, 2], result[120, 159, 0])
        self.assertGreater(result[120, 160, 2], result[120, 159, 2])
        self.assertTrue(np.array_equal(result[0, 0], frame[0, 0]))
        self.assertGreater(result[120, 159, 2], result[30, 159, 2])

    def test_two_independent_palm_lights(self):
        import numpy as np

        hands = {"Left": palm(0.20, 0.42), "Right": palm(0.80, 0.42)}
        sources = palm_sources(hands, 0)
        self.assertEqual(len(sources), 2)
        frame = np.full((240, 320, 3), 100, np.uint8)
        single = frame.copy()
        both = frame.copy()
        relight(single, sources[:1])
        relight(both, sources)
        self.assertGreater(both[125, 64, 2], 100)
        self.assertGreater(both[125, 256, 2], 100)
        self.assertEqual(single[125, 256, 2], 100)
        self.assertEqual(both[0, 160, 2], 100)

    def test_light_lifecycle_preserves_raw_frame(self):
        import numpy as np

        raw = np.full((240, 320, 3), 100, np.uint8)
        a = AshuraArrow()
        output = raw.copy()
        a.apply_lighting(output, 0)
        self.assertTrue(np.array_equal(output, raw))
        a.arm(1)
        a.fire_hands = {"Left": palm(0.2, 0.4), "Right": palm(0.8, 0.4)}
        a.apply_lighting(output, 1)
        self.assertFalse(np.array_equal(output, raw))
        a.fire_hands = {}
        output = raw.copy()
        a.apply_lighting(output, 1.1)
        self.assertTrue(np.array_equal(output, raw))
        a.state = "ready"
        a.sprite_points = ((0.2, 0.4), (0.8, 0.4))
        a.apply_lighting(output, 1.2)
        self.assertFalse(np.array_equal(output, raw))
        a.state = "shot"
        output = raw.copy()
        a.apply_lighting(output, 1.3)
        self.assertTrue(np.array_equal(output, raw))

    def test_sprite_endpoints_both_screen_orientations(self):
        import numpy as np

        a, b = (12, 40), (150, 10)
        for c, d in (((30, 100), (250, 65)), ((250, 65), (30, 100))):
            m = anchor_transform(a, b, c, d)
            self.assertTrue(np.allclose(m @ np.array([*a, 1]), c))
            self.assertTrue(np.allclose(m @ np.array([*b, 1]), d))

    def test_real_animated_sprite_render_and_loop(self):
        import numpy as np

        sprite = ArrowSprite()
        self.assertEqual(len(sprite.frames), 24)
        self.assertAlmostEqual(sprite.duration, 1.2)
        self.assertIs(sprite.frame_at(0.01), sprite.frame_at(sprite.duration + 0.01))
        base = np.zeros((480, 640, 3), np.uint8)
        other = base.copy()
        sprite.draw(base, (0.25, 0.40), (0.75, 0.28), 0.01)
        sprite.draw(other, (0.25, 0.40), (0.75, 0.28), 0.21)
        self.assertTrue(base.any())
        self.assertFalse(base[0, 0].any())
        self.assertFalse(np.array_equal(base, other))

    def test_flash_five_seconds_no_rearm_or_graphics(self):
        import numpy as np

        a = AshuraArrow()
        a.arm(0)
        a.tick(0.1, True, (0.10, 0))
        a.tick(0.3, True, (0.10, 0))
        self.assertEqual(a.state, "ready")
        # Moving toward the face does not start the overlay.
        a.tick(0.4, right_relative=(0, 0), scale=0.2)
        a.tick(0.5, right_relative=(0, 0), scale=0.2)
        self.assertEqual(a.state, "ready")
        a.sprite_points = ((0.2, 0.3), (0.7, 0.3))
        a.tick(0.6, right_relative=(0.30, 0), scale=0.2)
        a.tick(0.7, right_relative=(0.30, 0), scale=0.2)
        self.assertEqual(a.state, "shot")
        self.assertIsNone(a.sprite_points)
        self.assertAlmostEqual(a.deadline, 5.7)
        for t in (0.7, 2, 5.69):
            a.arm(t)
            self.assertEqual(a.state, "shot")
            frame = np.zeros((48, 64, 3), np.uint8)
            a.draw(frame, t)
            self.assertTrue((frame == 255).all())
        a.tick(5.7)
        self.assertEqual(a.state, "idle")

    def test_domain_timer_independent_of_ashura(self):
        domain = DomainTimer()
        self.assertFalse(domain.activate(0, False))
        self.assertTrue(domain.activate(1, True))
        for boost in (False, True):
            a = AshuraArrow()
            a.arm(2)
            if boost:
                for t in (2.1, 2.3, 2.4):
                    a.observe_boost(t, True)
                self.assertTrue(a.boosted)
            a.tick(3, True, (0, 0))
            a.tick(3.2, True, (0, 0))
            self.assertEqual(a.state, "ready")
            self.assertTrue(domain.active(3.2))
            a.tick(3.3, right_relative=(0.15, 0), scale=0.2)
            a.tick(3.4, right_relative=(0.15, 0), scale=0.2)
            self.assertEqual(a.label(), "ENHANCED SHOT" if boost else "SHOT")
            self.assertTrue(domain.active(3.4))
        self.assertTrue(domain.active(20.99))
        self.assertFalse(domain.active(21))

    def test_motion_four_directions(self):
        for dx, dy, label in (
            (0.06, 0, "HORIZONTAL SLASH"),
            (0, 0.06, "VERTICAL SLASH"),
            (0.06, -0.06, "RIGHT DIAGONAL SLASH"),
            (-0.06, -0.06, "LEFT DIAGONAL SLASH"),
        ):
            for sign in (-1, 1):
                s = MotionSlash()
                self.assertTrue(
                    any(
                        s.observe("Right", (sign * i * dx, sign * i * dy), 1 + i * 0.04, 0.2)
                        for i in range(4)
                    )
                )
                self.assertEqual(s.label, label)

    def test_motion_rejects_slow_stationary_and_reversal(self):
        for points, dt in (
            ([(0.01 * i, 0) for i in range(4)], 0.1),
            ([(0, 0)] * 4, 0.04),
            ([(0, 0), (0.06, 0), (0, 0), (0.06, 0)], 0.04),
        ):
            s = MotionSlash()
            self.assertFalse(
                any(s.observe("Left", p, 1 + i * dt, 0.2) for i, p in enumerate(points))
            )

    def test_motion_gap_and_reset(self):
        s = MotionSlash()
        s.observe("Left", (0, 0), 1, 0.2)
        s.observe("Left", (0.06, 0), 1.04, 0.2)
        self.assertFalse(s.observe("Left", (0.2, 0), 1.5, 0.2))
        s.reset()
        self.assertFalse(s.history)
        self.assertIsNone(s.previous)

    def test_motion_pose_flow_fallback(self):
        # Проверяем объединение источников на синтетических данных без камеры.
        import numpy as np
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        import sys

        fake_cv = NS(
            resize=lambda f, sz: np.zeros((sz[1], sz[0], 3), np.uint8),
            cvtColor=lambda f, code: f[:, :, 0],
            COLOR_BGR2GRAY=1,
        )
        frame = np.zeros((240, 320, 3), np.uint8)
        lm = [NS(x=0.5, y=0.5, visibility=0.0) for _ in range(33)]
        for i, x, y in ((11, 0.4, 0.3), (12, 0.6, 0.3), (13, 0.4, 0.5), (15, 0.35, 0.6)):
            lm[i] = NS(x=x, y=y, visibility=0.9)
        result = NS(pose_landmarks=NS(landmark=lm))
        s = MotionSlash()
        with (
            patch.dict(sys.modules, {"cv2": fake_cv}),
            patch.object(s, "flow", return_value=(0.075, 0)) as flow,
        ):
            s.update(frame, result, 1)
            lm[15].visibility = 0.1
            s.update(frame, result, 1.04)
            s.update(frame, result, 1.08)
            self.assertEqual(flow.call_count, 2)
            self.assertEqual(s.label, "HORIZONTAL SLASH")
            s.update(frame, result, 1.32)
            self.assertNotIn("Left", s.arms)

    def test_ashura_left_two_fingers(self):
        points = palm(0.5, 0.5)
        points[2] = (0.46, 0.47, 0)
        points[4] = (0.46, 0.53, 0)
        for base in (13, 17):
            points[base + 3] = points[base]
        self.assertTrue(left_shape(points))
        for base in (5, 9):
            folded = points.copy()
            folded[base + 3] = folded[base]
            self.assertFalse(left_shape(folded))
        for base in (13, 17):
            opened = points.copy()
            opened[base + 3] = palm(0.5, 0.5)[base + 3]
            self.assertFalse(left_shape(opened))
        thumb_up = points.copy()
        thumb_up[4] = (0.46, 0.40, 0)
        self.assertFalse(left_shape(thumb_up))

    def test_voice(self):
        for word in ("отворись", "отварись", "отворис", "ну отворись"):
            self.assertEqual(match_command(word), "ashura")
        self.assertEqual(match_command("расширение территории"), "domain")
        for word in ("привет", "отвали", "смотри", ""):
            self.assertIsNone(match_command(word))

    def test_ashura_sequence(self):
        a = AshuraArrow()
        a.tick(0, True, (0, 0))
        self.assertEqual(a.state, "idle")
        a.arm(1)
        a.tick(1.1, True, (0, 0))
        a.tick(1.4, True, (0, 0))
        self.assertEqual(a.state, "ready")
        a.tick(1.5, right_relative=(0.01, 0), scale=0.2)
        self.assertEqual(a.state, "ready")
        a.tick(1.6, right_relative=(0.15, 0), scale=0.2)
        a.tick(1.7, right_relative=(0.15, 0), scale=0.2)
        self.assertEqual(a.state, "shot")
        a.tick(6.7)
        self.assertEqual(a.state, "idle")

    def test_ashura_no_pose_or_tracking(self):
        a = AshuraArrow()
        a.arm(0)
        a.tick(0.1, True, (0, 0))
        a.tick(0.2, False)
        a.tick(0.4, True, (0, 0))
        self.assertEqual(a.state, "armed")
        a.tick(0.7, True, (0, 0))
        a.tick(1.4)
        self.assertEqual(a.state, "idle")
        a.arm(2)
        a.tick(21.99)
        self.assertEqual(a.state, "armed")
        a.tick(22)
        self.assertEqual(a.state, "idle")

    def test_torso_boundary(self):
        for degrees, expected in ((0, False), (10, False), (20, True), (45, True), (-20, True)):
            angle = math.radians(degrees)
            self.assertEqual(
                torso_turned((0, 0, 0), (0.2 * math.cos(angle), 0, 0.2 * math.sin(angle))), expected
            )

    def test_right_near_face_occlusion(self):
        nose = (0.5, 0.5, 0)
        wrist = (0.52, 0.53, 0)
        self.assertEqual(right_near_face(nose, 0.2, wrist, 0.25, None), (wrist, True))
        partial = palm(0.52, 0.53, True)
        self.assertEqual(right_near_face(nose, 0.2, wrist, 0.35, partial), (partial[0], True))
        self.assertEqual(right_near_face(nose, 0.2, wrist, 0.10, None), (None, False))
        self.assertFalse(right_near_face(nose, 0.2, (0.9, 0.9, 0), 0.9, None)[1])

    def test_boost_full_twenty_seconds(self):
        a = AshuraArrow()
        a.arm(0)
        for t in (19.2, 19.4, 19.5):
            a.observe_boost(t, True)
        self.assertEqual(a.label(), "BOOST")
        self.assertAlmostEqual(a.deadline, 39.2)
        a.observe_boost(20, True)
        self.assertAlmostEqual(a.deadline, 39.2)
        a.tick(39.19)
        self.assertEqual(a.label(), "BOOST")
        a.tick(39.2)
        self.assertIsNone(a.label())

    def test_palms_facing_camera(self):
        right = palm(0.7, 0.5)
        left = [(1 - x, y, z) for x, y, z in right]
        self.assertTrue(palm_facing_camera(right, "Right"))
        self.assertTrue(palm_facing_camera(left, "Left"))
        self.assertFalse(palm_facing_camera(right, "Left"))
        self.assertFalse(palm_facing_camera(left, "Right"))
        self.assertFalse(palm_facing_camera(palm(0.5, 0.5, True), "Right"))
        shifted = [(x - 0.4, y + 0.1, z) for x, y, z in right]
        self.assertTrue(palm_facing_camera(shifted, "Right"))

    def test_optional_boost(self):
        a = AshuraArrow()
        a.observe_boost(0, True)
        self.assertFalse(a.boosted)
        a.arm(1)
        a.observe_boost(1.1, True)
        a.observe_boost(1.25, False)
        a.observe_boost(1.4, True)
        a.observe_boost(1.58, True)
        self.assertTrue(a.boosted)
        a.observe_boost(1.7, True)
        self.assertTrue(a.boosted)
        self.assertEqual(a.label(), "BOOST")
        a.observe_boost(1.8, False)
        a.tick(2, True, (0, 0))
        a.tick(2.3, True, (0, 0))
        self.assertEqual(a.label(), "ASHURA ARROW")
        a.tick(2.4, right_relative=(0.15, 0), scale=0.2)
        a.tick(2.5, right_relative=(0.15, 0), scale=0.2)
        self.assertEqual(a.label(), "ENHANCED SHOT")
        a.tick(7.5)
        self.assertFalse(a.boosted)
        self.assertIsNone(a.label())
        a.arm(8)
        self.assertEqual(a.label(), "ASHURA ARMED")
        self.assertFalse(a.boosted)

    def test_fire_masks_follow_palms(self):
        import numpy as np

        a = AshuraArrow()
        right = palm(0.75, 0.50)
        left = [(1 - x, y, z) for x, y, z in right]
        both = {"Left": left, "Right": right}
        a.update_fire(both, 0)
        self.assertFalse(a.fire_hands)
        a.arm(1)
        a.update_fire(both, 1.1)
        self.assertTrue(a.boosted)
        self.assertEqual(a.label(), "BOOST")
        a.update_fire(both, 1.3)
        a.update_fire(both, 1.4)
        self.assertTrue(a.boosted)
        self.assertEqual(set(a.fire_hands), {"Left", "Right"})
        frame = np.zeros((480, 640, 3), np.uint8)
        for points in a.fire_hands.values():
            fire_palm(frame, points, 1.4)
        self.assertGreater(np.count_nonzero(frame[:, :250]), 100)
        self.assertGreater(np.count_nonzero(frame[:, 390:]), 100)
        self.assertFalse(frame[:, 250:390].any())
        self.assertGreater(len(np.unique(frame[:, :, 1])), 10)
        other = np.zeros_like(frame)
        for points in a.fire_hands.values():
            fire_palm(other, points, 1.7)
        self.assertFalse(np.array_equal(frame, other))
        a.update_fire({"Left": left}, 1.5)
        self.assertFalse(a.fire_hands)
        self.assertTrue(a.boosted)
        a.update_fire(both, 1.6)
        self.assertEqual(len(a.fire_hands), 2)
        a.update_fire({"Left": right, "Right": right}, 1.7)
        self.assertFalse(a.fire_hands)
        self.assertTrue(a.boosted)

    def test_slash_both_hands(self):
        for hand, direction in [("Right", -1), ("Left", 1)]:
            s = SlashGesture()
            self.assertTrue(
                any(
                    s.observe(hand, palm(0.5 + direction * i * 0.065, 0.5), 1 + i * 0.04)
                    for i in range(4)
                )
            )

    def test_slash_edge_view(self):
        def edge(x, bent=False):
            points = [(x, y, px - x) for px, y, z in palm(x, 0.5)]
            # Частично перекрытый указательный: угол не распознаётся надёжно.
            points[7] = (x, 0.45, points[7][2])
            if bent:
                points[20] = points[17]
            return points

        for direction in (-1, 1):
            s = SlashGesture()
            self.assertTrue(
                any(
                    s.observe("Right", edge(0.5 + direction * i * 0.065), 1 + i * 0.04)
                    for i in range(4)
                )
            )
        s = SlashGesture()
        self.assertFalse(
            any(s.observe("Right", edge(0.5 + i * 0.065, True), 1 + i * 0.04) for i in range(4))
        )

    def test_slash_rejects_other_motion(self):
        for mode in ("vertical", "static", "bent", "slow"):
            s = SlashGesture()
            results = [
                s.observe(
                    "Left",
                    palm(
                        0.4 + (0 if mode in ("vertical", "static") else i * 0.065),
                        0.4 + (i * 0.065 if mode == "vertical" else 0),
                        mode == "bent",
                    ),
                    1 + i * (0.12 if mode == "slow" else 0.04),
                )
                for i in range(4)
            ]
            self.assertFalse(any(results))


if __name__ == "__main__":
    unittest.main()
