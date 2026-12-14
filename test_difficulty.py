import random
import unittest

from arcade_hazards import ArcadeHazards, random_zone, MAX_HP
from difficulty import ATTACK_INTERVALS, COUNTER_DAMAGE, EASY, MEDIUM, HARD
from mahoraga_game import SLASH_TYPES


class DifficultyTests(unittest.TestCase):
    def test_intervals_and_zone_types(self):
        for mode, (low, high) in ATTACK_INTERVALS.items():
            hazards = ArcadeHazards(0, random.Random(7), mode)
            self.assertTrue(all(low <= hazards.next_delay() <= high for _ in range(100)))
            allowed = {"line", "circle"} if mode == EASY else {"line", "circle", "half", "full"}
            self.assertEqual({random_zone(hazards.rng, mode).kind for _ in range(300)}, allowed)

    def test_prediction_learns_and_resets(self):
        hazards = ArcadeHazards(0, difficulty=MEDIUM)
        label = next(iter(SLASH_TYPES))
        for now in range(6):
            self.assertFalse(hazards.counter_for_slash(label, now, set()))
        self.assertTrue(hazards.counter_for_slash(label, 6, set()))
        self.assertEqual(hazards.hp, MAX_HP - COUNTER_DAMAGE)
        hazards.reset(10)
        self.assertEqual(hazards.brain.examples, 0)
        self.assertFalse(hazards.brain.history)
        self.assertFalse(hazards.counter_for_slash(label, 11, set()))

    def test_adapted_counter_hard_only(self):
        label = next(iter(SLASH_TYPES))
        for mode in (EASY, MEDIUM, HARD):
            hazards = ArcadeHazards(0, difficulty=mode)
            self.assertEqual(hazards.counter_for_slash(label, 1, {label}), mode == HARD)
            self.assertEqual(hazards.hp, MAX_HP - (COUNTER_DAMAGE if mode == HARD else 0))
