import unittest
from unittest.mock import patch
import numpy as np
from arcade_hazards import ArcadeHazards, Zone, MAX_HP
from domain_timer import DomainTimer, activate_domain, DOMAIN_ATTACK_PAUSE
from domain_preview import compose_preview, PREVIEW_RED_OPACITY, PREVIEW_RED_BGR
from mahoraga_game import MahoragaGame


class TestDomainPreview(unittest.TestCase):
    def test_tint_only_background(self):
        frame = np.full((2, 2, 3), 100, np.uint8)
        blurred = np.full_like(frame, 60)
        mask = np.array([[1.0, 0.0], [0.5, 0.0]])
        tinted = compose_preview(frame, blurred, mask)
        expected = (
            blurred[0, 1] * (1 - PREVIEW_RED_OPACITY)
            + np.array(PREVIEW_RED_BGR) * PREVIEW_RED_OPACITY
        ).astype(np.uint8)
        np.testing.assert_array_equal(tinted[0, 0], frame[0, 0])
        np.testing.assert_array_equal(tinted[0, 1], expected)
        self.assertGreater(tinted[0, 1, 2], tinted[0, 1, 0])
        plain = compose_preview(frame, blurred, mask, tint=False)
        np.testing.assert_array_equal(plain[0, 1], blurred[0, 1])

    def test_only_surviving_adapted_opponent_paused(self):
        game = MahoragaGame()
        hazards = ArcadeHazards(0)
        timer = DomainTimer()
        self.assertFalse(activate_domain(timer, game, hazards, 10, False))
        self.assertEqual(hazards.suppressed_until, 0)
        self.assertTrue(activate_domain(timer, game, hazards, 10, True))
        self.assertEqual(game.state, "won")
        self.assertEqual(hazards.suppressed_until, 0)
        self.assertTrue(game.restart(15, adapted=True))
        hazards.reset(15)
        hazards.zone = Zone("full", ())
        hazards.warning_start = 15
        hazards.warning_end = 18
        self.assertTrue(activate_domain(timer, game, hazards, 16, True))
        self.assertEqual(game.state, "playing")
        self.assertIsNone(hazards.zone)
        self.assertEqual(hazards.suppressed_until, 16 + DOMAIN_ATTACK_PAUSE)
        for t in (16, 18, 30.99):
            hazards.update(t, mask_provider=lambda: self.fail("Unexpected zone"))
            self.assertIsNone(hazards.zone)
            self.assertEqual(hazards.hp, MAX_HP)
        with patch.object(hazards.rng, "uniform", return_value=0):
            hazards.update(31)
        self.assertIsNotNone(hazards.zone)
        hazards.reset(40)
        self.assertEqual(hazards.suppressed_until, 40)
