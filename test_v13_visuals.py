import unittest
from types import SimpleNamespace
import numpy as np
from game_mode import CLASSIC, FULL_BODY
from scenery import (
    Arena,
    CLEAN,
    DOMAIN,
    CRATER,
    ASHURA,
    panorama,
    battle_backgrounds,
    compose_player,
)
from domain_scene import shrine_layers, compose_domain, clean_silhouette, light_profile


class VisualTests(unittest.TestCase):
    def test_domain_pending_and_combination(self):
        for mode in (CLASSIC, FULL_BODY):
            a = Arena()
            a.begin_domain()
            left, right = battle_backgrounds(a, mode, 100, 100, 120, True, True, "idle", False)
            self.assertEqual(a.stage, CLEAN)
            self.assertFalse(left.any())
            if mode == CLASSIC:
                self.assertFalse(right.any())
            else:
                np.testing.assert_array_equal(right, shrine_layers(120, 100))
            a.record_ashura()
            battle_backgrounds(a, mode, 100, 100, 120, True, False, "shot", False)
            self.assertEqual(a.stage, ASHURA)
            after = battle_backgrounds(a, mode, 100, 100, 120, False, False, "idle", False)
            self.assertEqual(a.stage, CRATER)
            for actual, expected in zip(after, panorama(CRATER, mode, 100, 100, 120)):
                np.testing.assert_array_equal(actual, expected)
            a.reset()
            a.begin_domain()
            battle_backgrounds(a, mode, 100, 100, 120, False, False, "idle", False)
            self.assertEqual(a.stage, DOMAIN)

    def test_red_both_halves_only_preparation_and_palms(self):
        a = Arena()
        base = panorama(CLEAN, CLASSIC, 100, 100, 120)
        for state, sign, boost, red in [
            ("idle", True, False, True),
            ("armed", True, False, False),
            ("ready", True, False, False),
            ("shot", True, False, False),
            ("armed", False, True, True),
            ("idle", False, False, False),
        ]:
            pair = battle_backgrounds(a, CLASSIC, 100, 100, 120, False, sign, state, boost)
            self.assertEqual([not np.array_equal(p, b) for p, b in zip(pair, base)], [red, red])

    def test_pose_never_cuts_triangle(self):
        pts = [SimpleNamespace(x=0.5, y=0.5, visibility=1.0) for _ in range(33)]
        # Bent arm poses that used to create a cut-out triangle.
        for i, x, y in [
            (11, 0.4, 0.3),
            (12, 0.6, 0.3),
            (13, 0.13, 0.6),
            (15, 0.4, 0.32),
            (23, 0.42, 0.8),
        ]:
            pts[i].x = x
            pts[i].y = y
        pose = SimpleNamespace(pose_landmarks=SimpleNamespace(landmark=pts))
        frame = np.full((100, 120, 3), 150, np.uint8)
        mask = np.ones((100, 120), np.float32)
        bg = np.zeros_like(frame)
        normal = compose_player(frame, mask, bg, pose)
        np.testing.assert_array_equal(normal, frame)
        expected = np.minimum(frame * light_profile(mask, CLASSIC), 255).astype(np.uint8)
        np.testing.assert_array_equal(compose_domain(frame, mask, CLASSIC, pose), expected)
