import unittest
import numpy as np
from mahoraga_game import MahoragaGame, SLASH_TYPES
from arcade_hazards import ArcadeHazards, MAX_HP
from difficulty import HARD, MEDIUM
from hard_round import request_ashura, enforce_phase
from domain_timer import DomainTimer, activate_domain
from ashura_module import AshuraArrow
from pause_state import GameClock


class HardEncounterTests(unittest.TestCase):
    def setUp(self):
        self.game = MahoragaGame()
        self.game.configure_difficulty(HARD, 100.0)
        self.phase = self.game.hard_round
        self.hazards = ArcadeHazards(100.0, difficulty=HARD)
        self.arrow = AshuraArrow()
        self.dom = DomainTimer()

    def test_no_ordinary_victory(self):
        kinds = list(SLASH_TYPES)
        for i in range(10):
            self.game.slash(kinds[i % 2], 100 + i)
        self.assertEqual(self.game.state, "playing")
        self.assertFalse(self.game.domain(140))
        self.assertFalse(self.game.ashura(True, 150, 155))
        self.assertEqual(self.game.state, "playing")
        self.assertFalse(self.game.domain(189.999))
        self.assertFalse(self.game.domain(197))
        self.assertFalse(self.game.ashura(True, 198, 203))

    def test_one_valid_window_and_boost(self):
        self.assertTrue(activate_domain(self.dom, self.game, self.hazards, 190, True))
        self.assertEqual(self.hazards.suppressed_until, 198)
        self.assertTrue(request_ashura(self.game, self.hazards, self.arrow, 191))
        self.assertEqual(self.arrow.state, "armed")
        self.assertFalse(self.game.ashura(False, 193, 198))
        self.assertFalse(self.game.domain(195))
        self.assertEqual(self.phase.open_until, 198)
        self.assertTrue(self.game.ashura(True, 197.999, 202.999))
        self.assertEqual(self.game.state, "won")

    def test_late_shot_and_no_second_opening(self):
        self.assertTrue(self.game.domain(196.999))
        self.assertFalse(self.game.domain(197))
        self.assertFalse(self.game.ashura(True, 205, 210))
        self.assertEqual(self.game.state, "playing")

    def test_rapid_cadence_and_gate(self):
        self.assertFalse(request_ashura(self.game, self.hazards, self.arrow, 101))
        self.assertEqual(self.arrow.state, "idle")
        self.assertTrue(self.hazards.rapid)
        resolved = []
        mask = np.zeros((100, 100), np.float32)
        for t in range(101, 106):
            self.hazards.update(
                t, mask_provider=lambda: mask, on_resolve=lambda z: resolved.append(t)
            )
            self.assertEqual(self.hazards.warning_end, t + 1)
        self.assertEqual(resolved, [102, 103, 104, 105])
        enforce_phase(self.game, self.hazards, self.arrow, 190)
        self.hazards.update(190)
        self.assertIsNone(self.hazards.zone)
        self.assertFalse(
            self.hazards.counter_for_slash(next(iter(SLASH_TYPES)), 191, set(SLASH_TYPES))
        )
        self.assertEqual(self.hazards.hp, MAX_HP)
        self.assertTrue(self.game.domain(192))
        self.assertTrue(request_ashura(self.game, self.hazards, self.arrow, 193))
        enforce_phase(self.game, self.hazards, self.arrow, 200)
        self.assertEqual(self.arrow.state, "idle")
        self.hazards.update(200)
        self.assertEqual(self.hazards.warning_end, 201)
        self.hazards.reset(201)
        self.assertFalse(self.hazards.rapid)

    def test_early_domain_no_attack_suppression(self):
        self.assertTrue(activate_domain(self.dom, self.game, self.hazards, 120, True))
        self.assertEqual(self.hazards.suppressed_until, 100)
        self.assertFalse(request_ashura(self.game, self.hazards, self.arrow, 121))
        self.assertEqual(self.game.state, "playing")

    def test_pause_clock_does_not_advance_phase(self):
        t = [0.0]
        clock = GameClock(source=lambda: t[0])
        self.game.configure_difficulty(HARD, clock.now())
        t[0] = 80
        clock.pause()
        t[0] = 200
        self.assertFalse(self.game.domain(clock.now()))
        clock.resume()
        t[0] = 210
        self.assertTrue(self.game.domain(clock.now()))

    def test_normal_modes_unmodified(self):
        self.game.configure_difficulty(MEDIUM, 100)
        self.assertTrue(request_ashura(self.game, self.hazards, self.arrow, 100))
        self.assertTrue(self.game.ashura(True, 101, 106))
        self.assertEqual(self.game.state, "won")
