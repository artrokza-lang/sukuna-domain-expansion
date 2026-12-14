import random
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from arcade_hazards import ArcadeHazards, Zone, overlap_score, random_zone
from display_panel import CharacterPanel
from mahoraga_game import MahoragaGame


class TestArcadeHazards(unittest.TestCase):
    def test_lines_always_reach_two_frame_edges(self):
        import math

        for h, w in ((100, 200), (200, 100), (480, 640)):
            for angle in (0, math.pi / 2, math.pi / 4, -math.pi / 4):
                for x, y in ((0.12, 0.12), (0.5, 0.5), (0.88, 0.88), (0.12, 0.88)):
                    mask = Zone("line", (x, y, angle)).mask(h, w)
                    edges = [mask[0].any(), mask[-1].any(), mask[:, 0].any(), mask[:, -1].any()]
                    self.assertGreaterEqual(sum(map(int, edges)), 2)

    def test_actual_sixteen_frames(self):
        panel = CharacterPanel()
        self.assertEqual(len(panel.frames), 16)
        self.assertFalse(
            np.array_equal(panel.panel_at_height(320, 0), panel.panel_at_height(320, 5))
        )
        self.assertTrue(np.array_equal(panel.panel_at_height(320), panel.panel_at_height(320, 0)))

    def test_zone_geometry_and_random_variants(self):
        self.assertEqual(Zone("half", ("left",)).mask(100, 200).sum(), 10000)
        self.assertEqual(Zone("full", ()).mask(100, 200).sum(), 20000)
        for z in (Zone("line", (0.5, 0.5, 0.0, 0.5)), Zone("circle", (0.5, 0.5))):
            mask = z.mask(100, 200)
            self.assertTrue(mask[50, 100])
            self.assertFalse(mask[0, 0])
        rng = random.Random(12)
        self.assertEqual(
            {random_zone(rng).kind for _ in range(100)}, {"line", "circle", "half", "full"}
        )

    def test_score_is_aggregate_overlap(self):
        person = np.ones((10, 10), np.float32)
        zone = np.zeros_like(person, dtype=bool)
        self.assertEqual(overlap_score(person, zone), 0)
        zone[0, 0] = True
        self.assertEqual(overlap_score(person, zone), 1)
        zone[:2] = True
        self.assertEqual(overlap_score(person, zone), 3)
        zone[:4] = True
        self.assertEqual(overlap_score(person, zone), 3)
        self.assertEqual(overlap_score(np.zeros_like(person), zone), 0)
        sprite = np.zeros((10, 10), np.uint8)
        sprite[3, 3] = 255
        self.assertEqual(overlap_score(person, zone, sprite), 10)
        zone[:, :] = False
        zone[9, 9] = True
        self.assertEqual(overlap_score(person, zone, sprite), 1)

    def test_warning_visible_for_two_seconds_then_one_score_and_animation(self):
        g = ArcadeHazards(0, random.Random(19))
        first = g.next_at
        self.assertTrue(0 <= first <= 10)
        with patch("arcade_hazards.random_zone", return_value=Zone("line", (0.5, 0.5, 0))):
            g.update(first)
        calls = []

        def mask():
            calls.append(1)
            return np.ones((10, 10))

        g.update(first + 1.99, mask_provider=mask)
        g.update(first + 2.1, mask_provider=mask, sample_time=first + 1.9)
        self.assertFalse(calls)
        hit = first + 2.2
        g.update(
            hit, mask_provider=mask, sample_time=hit, sprite_alpha=np.full((10, 10), 255, np.uint8)
        )
        self.assertEqual(g.hp, 10)
        self.assertEqual(calls, [1])
        self.assertEqual(g.frame_index(hit), 0)
        g.update(hit + 0.4, mask_provider=mask)
        self.assertGreater(g.frame_index(hit + 0.4), 0)
        self.assertEqual(calls, [1])
        g.update(hit + 0.81, mask_provider=mask)
        self.assertIsNone(g.animation_start)
        self.assertTrue(hit + 0.81 <= g.next_at <= hit + 10.81)

    def test_full_zone_deflection_no_hp_loss(self):
        g = ArcadeHazards(0, random.Random(19))
        start = g.next_at
        with patch("arcade_hazards.random_zone", return_value=Zone("full", ())):
            g.update(start)
        self.assertFalse(g.record_slash(start - 0.01))
        self.assertTrue(g.record_slash(start + 2.5))
        g.update(
            start + 3,
            mask_provider=lambda: self.fail("Deflected event must not evaluate collision"),
            sprite_alpha=np.full((10, 10), 255, np.uint8),
        )
        self.assertEqual(g.hp, 20)
        self.assertEqual(g.result, "Отразил")
        self.assertIsNotNone(g.animation_start)

    def test_other_zones_and_late_events_cannot_deflect(self):
        for kind, values in (
            ("circle", (0.5, 0.5)),
            ("half", ("left",)),
            ("line", (0.5, 0.5, 0.0, 0.5)),
        ):
            g = ArcadeHazards(0, random.Random(19))
            start = g.next_at
            g.update(start)
            g.zone = Zone(kind, values)
            self.assertFalse(g.record_slash(start + 1))
        g = ArcadeHazards(0, random.Random(19))
        start = g.next_at
        with patch("arcade_hazards.random_zone", return_value=Zone("full", ())):
            g.update(start)
        self.assertFalse(g.record_slash(start + 3.01))
        g.update(
            start + 3.1,
            mask_provider=lambda: np.ones((10, 10)),
            sprite_alpha=np.full((10, 10), 255, np.uint8),
        )
        self.assertEqual(g.hp, 10)
        self.assertEqual(g.result, "−10 HP")

    def test_flash_and_pause_never_score_hidden_warning(self):
        g = ArcadeHazards(0, random.Random(1))
        g.update(g.next_at)
        g.update(15, visible=False, mask_provider=lambda: self.fail("Hidden warning scored"))
        self.assertEqual(g.hp, 20)
        self.assertIsNone(g.zone)
        g.paused = True
        g.update(20, mask_provider=lambda: self.fail("Paused warning scored"))
        self.assertIsNone(g.zone)
        g.reset(30)
        self.assertEqual(g.hp, 20)
        self.assertFalse(g.paused)

    def test_red_overlay_and_hp_loss(self):
        g = ArcadeHazards(0, random.Random(1))
        g.zone = Zone("half", ("left",))
        frame = np.zeros((240, 320, 3), np.uint8)
        g.draw(frame, 0)
        self.assertGreater(frame[30, 30, 2], 0)
        self.assertEqual(frame[30, 250, 2], 0)
        game = MahoragaGame()
        game.lose_hp()
        self.assertEqual(game.state, "lost")
        self.assertIn("ХП закончились", game.panel(0)[2])
