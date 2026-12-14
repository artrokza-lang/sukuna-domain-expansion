import math
import random
import unittest

import numpy as np
from arcade_hazards import ArcadeHazards, Zone, MAX_HP
from decal_tracking import screen
from display_panel import CharacterPanel
from hit_effects import HitEffects, SLASH_ANGLES, MAHORAGA_SLASH_LIFETIME
from mahoraga_game import MahoragaGame
from localization import tr


class TestHitEffects(unittest.TestCase):
    def setUp(self):
        self.fx = HitEffects(random.Random(22))
        self.mask = np.zeros((240, 320), np.float32)
        self.mask[30:210, 85:235] = 1
        self.frame = np.full((240, 320, 3), 200, np.uint8)
        self.axes = {(11, 12): (np.array((95.0, 120.0)), np.array((225.0, 120.0)))}

    def test_four_directions_random_positions_independent_expiry(self):
        for i, k in enumerate(SLASH_ANGLES):
            self.fx.mahoraga_hit(k, i, self.mask)
        self.assertEqual([d.angle for d in self.fx.mahoraga], list(SLASH_ANGLES.values()))
        self.assertEqual(len({(d.x, d.y) for d in self.fx.mahoraga}), 4)
        image = self.fx.draw_mahoraga(self.frame, self.mask, 4)
        self.assertTrue(np.any(image != self.frame))
        self.assertTrue(np.array_equal(image[self.mask == 0], self.frame[self.mask == 0]))
        self.fx.draw_mahoraga(self.frame, self.mask, MAHORAGA_SLASH_LIFETIME)
        self.assertEqual(len(self.fx.mahoraga), 3)
        self.fx.draw_mahoraga(self.frame, self.mask, 8)
        self.assertFalse(self.fx.mahoraga)

    def test_fade_opacity(self):
        self.fx.mahoraga_hit("HORIZONTAL SLASH", 0, self.mask)
        a = self.fx.draw_mahoraga(self.frame, self.mask, 0)
        b = self.fx.draw_mahoraga(self.frame, self.mask, 4)
        self.assertGreater(
            np.abs(a.astype(int) - self.frame).sum(), np.abs(b.astype(int) - self.frame).sum()
        )

    def test_current_animation_alpha(self):
        p = CharacterPanel()
        self.fx.mahoraga_hit("HORIZONTAL SLASH", 0, p.alpha_at_height(240))
        for index in (0, 5, 15, 0):
            base = p.panel_at_height(240, index)
            alpha = p.alpha_at_height(240, index)
            drawn = self.fx.draw_mahoraga(base, alpha, 1)
            self.assertTrue(np.array_equal(base[alpha == 0], drawn[alpha == 0]))
            self.assertEqual(len(self.fx.mahoraga), 1)
        self.assertEqual(len(p.frames), 16)

    def test_player_stripe_four_angles_and_clip(self):
        for angle in (0, math.pi / 2, math.pi / 4, -math.pi / 4):
            self.fx.player_hit(Zone("line", (0.5, 0.5, angle)), self.mask, 0, self.axes)
            piece = self.fx.player_lines[-1]
            d = screen(piece.b, self.axes[piece.pair]) - screen(piece.a, self.axes[piece.pair])
            self.assertAlmostEqual(math.atan2(d[1], d[0]), angle)
        frame = self.frame.copy()
        self.fx.draw_player(frame, self.mask, self.axes)
        self.assertTrue(np.any(frame != self.frame))
        self.assertTrue(np.array_equal(frame[self.mask == 0], self.frame[self.mask == 0]))

    def test_stripe_tracks_local_pose_not_mask_bbox(self):
        self.fx.player_hit(Zone("line", (0.5, 0.5, 0)), self.mask, 0, self.axes)
        piece = self.fx.player_lines[0]
        before = screen(piece.a, self.axes[piece.pair])
        delta = np.array((8.0, 20.0))
        moved = {k: (a + delta, b + delta) for k, (a, b) in self.axes.items()}
        np.testing.assert_allclose(screen(piece.a, moved[piece.pair]), before + delta)
        frame = self.frame.copy()
        self.fx.draw_player(frame, self.mask, moved)
        self.assertTrue(np.any(frame[140] != self.frame[140]))
        self.assertTrue(np.array_equal(frame[120], self.frame[120]))
        hidden = self.frame.copy()
        self.fx.draw_player(hidden, self.mask, {})
        np.testing.assert_array_equal(hidden, self.frame)

    def test_dust_and_no_mask_no_background(self):
        for z in (Zone("circle", (0.5, 0.5)), Zone("half", ("left",)), Zone("full", ())):
            self.fx.player_hit(z, self.mask, 0)
        self.assertTrue(all(d.shape for d in self.fx.player))
        self.assertGreater(len({d.size for d in self.fx.player}), 1)
        frame = self.frame.copy()
        self.fx.draw_player(frame, None)
        self.assertTrue(np.array_equal(frame, self.frame))
        self.fx.draw_player(frame, self.mask)
        self.assertTrue(np.any(frame != self.frame))
        self.assertTrue(np.array_equal(frame[self.mask == 0], self.frame[self.mask == 0]))

    def test_decals_persist_until_round_reset(self):
        hazards = ArcadeHazards(0)
        hazards.hp = 7
        self.fx.player_hit(Zone("full", ()), self.mask, 0)
        self.fx.player_hit(Zone("line", (0.5, 0.5, 0)), self.mask, 0, self.axes)
        self.fx.draw_player(self.frame.copy(), self.mask, self.axes)
        self.assertTrue(self.fx.player and self.fx.player_lines)
        self.assertEqual(hazards.hp, 7)

    def test_only_confirmed_hits_emit_effects(self):
        for zone, reflect, mask, expected in (
            (Zone("full", ()), True, self.mask, False),
            (Zone("circle", (0.01, 0.01)), False, self.mask, False),
            (Zone("line", (0.5, 0.5, 0)), False, self.mask, True),
        ):
            h = ArcadeHazards(0)
            h.zone = zone
            h.warning_start = 0
            h.warning_end = 2
            h.reflected = reflect
            hits = []
            h.update(2, mask_provider=lambda: mask, on_hit=lambda *a: hits.append(a))
            self.assertEqual(bool(hits), expected)
            h.update(2.1, mask_provider=lambda: mask, on_hit=lambda *a: hits.append(a))
            self.assertEqual(len(hits), int(expected))

    def test_restart_clears_effects(self):
        for adapted in (True, False):
            g = MahoragaGame()
            g._win(1, "ashura")
            self.fx.mahoraga_hit("VERTICAL SLASH", 0, self.mask)
            self.fx.player_hit(Zone("full", ()), self.mask, 0)
            self.fx.player_hit(Zone("line", (0.5, 0.5, 0)), self.mask, 0, self.axes)
            self.assertTrue(g.restart(2, adapted=adapted))
            self.fx.reset()
            self.assertFalse(self.fx.player or self.fx.player_lines or self.fx.mahoraga)
            self.assertEqual(g.ashura_immune, adapted)
