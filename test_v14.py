import unittest
import numpy as np
from game_mode import CLASSIC, FULL_BODY
from display_panel import CharacterPanel
from difficulty import HARD, MEDIUM, ATTACK_INTERVALS
from hard_round import resting_pose
from mahoraga_game import MahoragaGame
from scenery import panorama, CLEAN
from arcade_hazards import ArcadeHazards


class NewFeaturesTests(unittest.TestCase):
    def test_pose_tracks_phase_and_winning_window(self):
        g = MahoragaGame()
        g.configure_difficulty(HARD, 100)
        self.assertFalse(resting_pose(g, 189.999))
        self.assertTrue(resting_pose(g, 190))
        self.assertTrue(resting_pose(g, 196.999))
        self.assertFalse(resting_pose(g, 197))
        g.configure_difficulty(HARD, 100)
        self.assertTrue(g.domain(195))
        self.assertTrue(resting_pose(g, 202.999))
        self.assertFalse(resting_pose(g, 203))
        g.configure_difficulty(MEDIUM, 100)
        self.assertFalse(resting_pose(g, 190))

    def test_rest_sprite_and_correct_cache(self):
        p = CharacterPanel()
        self.assertIsNotNone(p.rest_frame)
        self.assertEqual(len(p.frames), 16)
        for mode in (FULL_BODY, CLASSIC):
            p.set_mode(mode)
            h = 240
            bg = panorama(CLEAN, mode, h, h, 320)[0]
            frame = np.zeros((h, 320, 3), np.uint8)
            normal = p.compose(frame, background=bg)
            rest = p.compose(frame, background=bg, resting=True)
            self.assertFalse(np.array_equal(normal, rest))
            alpha = p.alpha_at_height(h, 0, True)
            self.assertTrue((alpha > 0).any())
            np.testing.assert_array_equal(rest[:, :h][alpha == 0], bg[alpha == 0])
            np.testing.assert_array_equal(p.compose(frame, background=bg), normal)

    def test_hard_attack_wait(self):
        self.assertEqual(ATTACK_INTERVALS[HARD], (1, 2))
        h = ArcadeHazards(0, difficulty=HARD)
        self.assertTrue(all(1 <= h.next_delay() <= 2 for _ in range(100)))
