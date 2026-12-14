import unittest
from types import SimpleNamespace
from itertools import permutations
import numpy as np
from scenery import Arena, CLEAN, DOMAIN, ASHURA, CRATER, panorama, compose_player, red_preview
from game_mode import CLASSIC, FULL_BODY
from display_panel import CharacterPanel
from menu_ui import BODY_OUTLINE, scaled_body_outline, BODY_OUTLINE_ZOOM, BODY_OUTLINE_HEAD_Y
from calibration import body_in_frame


class TestScenery(unittest.TestCase):
    def test_both_orders_and_repeats(self):
        for order in permutations(("domain", "ashura")):
            arena = Arena()
            self.assertEqual(arena.stage, CLEAN)
            first = getattr(arena, "record_" + order[0])
            second = getattr(arena, "record_" + order[1])
            first()
            self.assertEqual(arena.stage, DOMAIN if order[0] == "domain" else ASHURA)
            first()
            self.assertEqual(arena.stage, DOMAIN if order[0] == "domain" else ASHURA)
            second()
            self.assertEqual(arena.stage, CRATER)
            for _ in range(3):
                first()
                second()
                self.assertEqual(arena.stage, CRATER)
            arena.reset(adapted=True)
            self.assertEqual(arena.stage, CRATER)
            arena.reset()
            self.assertEqual(arena.stage, CLEAN)

    def test_panorama_two_mode_crops(self):
        for stage in (CLEAN, DOMAIN, ASHURA, CRATER):
            left, right = panorama(stage, FULL_BODY, 240, 240, 320)
            self.assertEqual(left.shape, (240, 240, 3))
            self.assertEqual(right.shape, (240, 320, 3))
            self.assertFalse(np.array_equal(left, right[:, :240]))
            self.assertIs(panorama(stage, FULL_BODY, 240, 240, 320)[0], left)
            seated = panorama(stage, CLASSIC, 240, 240, 320)[0]
            self.assertFalse(np.array_equal(seated, left))
        self.assertFalse(
            np.array_equal(
                red_preview(CLEAN, FULL_BODY, 240, 240, 320),
                panorama(CLEAN, FULL_BODY, 240, 240, 320)[1],
            )
        )

    def test_no_real_background_leaks_and_domain_lighting(self):
        frame = np.full((80, 120, 3), 220, dtype=np.uint8)
        mask = np.zeros((80, 120), np.float32)
        mask[10:70, 40:80] = 1
        bg = panorama(CLEAN, FULL_BODY, 80, 80, 120)[1]
        for active in (True, False):
            out = compose_player(frame, mask, bg, None, active, FULL_BODY)
            np.testing.assert_array_equal(out[mask == 0], bg[mask == 0])
            self.assertTrue(np.all(out[40, 60] > 100))
        np.testing.assert_array_equal(compose_player(frame, None, bg), bg)

    def test_new_character_crop_and_alpha(self):
        p = CharacterPanel()
        self.assertEqual(len(p.frames), 16)
        self.assertGreater(p.frames[0].height, p.frames[0].width)
        h = 240
        full = p.alpha_at_height(h).copy()
        p.set_mode(CLASSIC)
        seated = p.alpha_at_height(h)
        self.assertFalse(np.array_equal(full, seated))
        self.assertGreater(np.count_nonzero(seated > 0.5), np.count_nonzero(full > 0.5))
        bg = panorama(ASHURA, CLASSIC, h, h, 320)[0]
        canvas = p.compose(np.zeros((h, 320, 3), np.uint8), background=bg)
        np.testing.assert_array_equal(canvas[:, :h][seated == 0], bg[seated == 0])

    def test_calibration_foot_crop(self):
        outline = scaled_body_outline()
        self.assertAlmostEqual(BODY_OUTLINE_ZOOM, 1.44)
        self.assertGreater(max(y for x, y in outline), 1)
        self.assertEqual(min(y for x, y in outline), BODY_OUTLINE_HEAD_Y)
        landmarks = [SimpleNamespace(x=0.5, y=0.5, visibility=1) for _ in range(33)]
        for i in (27, 28, 31, 32):
            landmarks[i].y = 1.05
            landmarks[i].visibility = 0
        self.assertTrue(
            body_in_frame(SimpleNamespace(pose_landmarks=SimpleNamespace(landmark=landmarks)))
        )


if __name__ == "__main__":
    unittest.main()
