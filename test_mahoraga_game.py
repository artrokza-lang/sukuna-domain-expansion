import unittest
import numpy as np
from mahoraga_game import MahoragaGame, SLASH_TYPES
from display_panel import CharacterPanel
from motion_slash import MotionSlash

H, V, R, L = SLASH_TYPES


def combo(game, kinds, start=1.0, interval=0.6):
    for i, kind in enumerate(kinds):
        game.slash(kind, start + i * interval)


class TestMahoragaGame(unittest.TestCase):
    def test_immune_slashes_neither_count_nor_break_combo(self):
        g = MahoragaGame()
        g.slash(V, 1)
        g.tick(4)
        self.assertEqual(g.slash_immune, {V})
        for i in range(10):
            now = 5 + i * 1.8
            g.slash(H if i % 2 == 0 else R, now)
            if i < 9:
                self.assertFalse(g.slash(V, now + 0.8))
                self.assertEqual(g.last_slash, now)
                self.assertEqual(len(g.slash_combo), i + 1)
                self.assertEqual(g.slash_immune, {V})
        self.assertEqual(g.state, "won")

    def test_immune_slash_does_not_prolong_three_second_timer(self):
        g = MahoragaGame()
        g.slash(V, 1)
        g.tick(4)
        g.slash(H, 5)
        g.slash(V, 7.9)
        g.slash(V, 8)
        self.assertEqual(g.slash_immune, {V, H})
        self.assertFalse(g.slash_combo)
        self.assertEqual(g.retry_at, 9)

    def test_boost_not_valid_after_first_normal_ashura(self):
        g = MahoragaGame()
        g.ashura(False, 1, 6)
        self.assertFalse(g.ashura(True, 8, 13))
        self.assertEqual(g.state, "playing")
        self.assertTrue(g.ashura(False, 14, 19))
        self.assertEqual(g.state, "won")

    def test_boost_with_domain_overlay_and_slow_frames(self):
        from ashura_module import AshuraArrow
        from domain_timer import DomainTimer
        from test_logic import palm

        g = MahoragaGame()
        g.slash(V, 1)
        g.tick(41)
        self.assertTrue(g.domain_immune)
        domain = DomainTimer()
        domain.activate(42, True)
        self.assertFalse(g.domain(42))
        a = AshuraArrow()
        a.arm(43)
        right = palm(0.75, 0.5)
        left = [(1 - x, y, z) for x, y, z in right]
        a.update_fire({"Left": left, "Right": right}, 43.4)
        self.assertTrue(a.fire_hands)
        self.assertEqual(a.label(), "BOOST")
        a.arm(43.8)  # duplicate voice activation must not erase the boost
        a.update_fire({}, 44)
        self.assertTrue(a.boosted)
        a.tick(44.4, True, (0, 0))
        a.tick(44.9, True, (0, 0))
        a.tick(45.3, right_relative=(0.15, 0), scale=0.2)
        a.tick(45.7, right_relative=(0.15, 0), scale=0.2)
        self.assertEqual(a.label(), "ENHANCED SHOT")
        self.assertTrue(domain.active(45.7))
        self.assertTrue(g.ashura(a.boosted, 45.7, a.deadline))
        self.assertEqual(g.state, "won")

    def test_adapted_restart_slash_history_and_paused_timer(self):
        g = MahoragaGame()
        combo(g, [H, V] * 5)
        won = g.won_at
        remaining = g.domain_adapt_at - won
        self.assertEqual(g.winning_technique, "slash")
        g.tick(1000)
        self.assertFalse(g.domain_immune)
        self.assertTrue(g.restart(1001, adapted=True))
        self.assertEqual(g.slash_immune, {H, V})
        self.assertAlmostEqual(g.domain_adapt_at, 1001 + remaining)
        self.assertFalse(g.slash(H, 1002))
        combo(g, [R, L] * 5, 1003)
        self.assertEqual(g.state, "won")
        self.assertTrue(g.restart(2000, adapted=True))
        self.assertEqual(g.slash_immune, set(SLASH_TYPES))
        self.assertAlmostEqual(g.domain_adapt_at, 2007.2)
        self.assertFalse(g.domain_immune)

    def test_adapted_restart_domain_grants_all_slash_and_domain_immunity(self):
        for start_with_slash in (False, True):
            g = MahoragaGame()
            if start_with_slash:
                g.slash(V, 1)
                g.tick(4)
            self.assertTrue(g.domain(5))
            self.assertTrue(g.restart(100, adapted=True))
            self.assertEqual(g.state, "playing")
            self.assertTrue(g.domain_immune)
            self.assertEqual(g.slash_immune, set(SLASH_TYPES))
            self.assertIsNone(g.domain_adapt_at)
            self.assertFalse(g.ashura_immune)
            self.assertFalse(g.domain(101))
            self.assertFalse(g.slash(R, 102))

    def test_adapted_restart_ashura_grants_immunity_to_both_versions(self):
        for boosted in (True, False):
            g = MahoragaGame()
            g.slash(V, 1)
            g.tick(4)
            g.ashura(boosted, 5, 10)
            if not boosted:
                g.ashura(False, 11, 16)
            remaining = g.domain_adapt_at - g.won_at
            self.assertEqual(g.winning_technique, "ashura")
            self.assertTrue(g.restart(100, adapted=True))
            self.assertEqual(g.slash_immune, {V})
            self.assertTrue(g.ashura_immune)
            self.assertAlmostEqual(g.domain_adapt_at, 100 + remaining)
            self.assertFalse(g.ashura(False, 101, 106))
            self.assertFalse(g.ashura(True, 102, 107))

    def test_adapted_restart_does_not_extend_nearly_expired_timer(self):
        g = MahoragaGame()
        g.slash(V, 1)
        g.tick(4)
        combo(g, [H, R] * 5, 14, interval=0.6)
        remaining = g.domain_adapt_at - g.won_at
        self.assertLess(remaining, 10)
        self.assertTrue(g.restart(100, adapted=True))
        self.assertEqual(g.slash_immune, {V, H, R})
        self.assertAlmostEqual(g.domain_adapt_at, 100 + remaining)
        g.tick(g.domain_adapt_at)
        self.assertTrue(g.domain_immune)

    def test_adapted_restart_preserves_expired_domain_immunity(self):
        g = MahoragaGame()
        g.slash(V, 1)
        g.tick(41)
        self.assertTrue(g.domain_immune)
        g.ashura(True, 42, 47)
        self.assertTrue(g.restart(100, adapted=True))
        self.assertTrue(g.domain_immune)
        self.assertTrue(g.ashura_immune)
        self.assertEqual(g.slash_immune, {V})
        self.assertFalse(g.domain(101))

    def test_fresh_restart_clears_all_history(self):
        g = MahoragaGame()
        g.slash(V, 1)
        g.tick(4)
        g.ashura(True, 5, 10)
        g.restart(100, adapted=True)
        self.assertTrue(g.restart(101, adapted=False))
        self.assertEqual(g.state, "playing")
        self.assertFalse(g.slash_immune or g.ashura_immune or g.domain_immune)
        self.assertIsNone(g.domain_adapt_at)
        self.assertIsNone(g.winning_technique)

    def test_restart_buttons_clickable_only_after_victory_title(self):
        g = MahoragaGame()
        panel = CharacterPanel()
        camera = np.full((480, 640, 3), 128, np.uint8)
        w = panel.panel_at_height(480).shape[1]
        boxes = panel.button_boxes(w, 480)
        centers = {mode: ((a + c) // 2, (b + d) // 2) for mode, (a, b, c, d) in boxes.items()}
        g.domain(1)
        panel.compose(camera, g, 3.99)
        self.assertIsNone(panel.button_at(*centers["adapted"]))
        display = panel.compose(camera, g, 4)
        for mode, center in centers.items():
            self.assertEqual(panel.button_at(*center), mode)
        self.assertIsNone(panel.button_at(w + 10, 240))
        self.assertTrue(np.array_equal(display[:, w:], camera))
        g.restart(5, adapted=True)
        panel.compose(camera, g, 5)
        self.assertIsNone(panel.button_at(*centers["adapted"]))

    def test_ten_mixed_slashes_win(self):
        for kinds in ((V,) * 9 + (H,), (V, H, R, V, H) * 2, (H, V, R, L, H) * 2):
            g = MahoragaGame()
            combo(g, kinds)
            self.assertEqual(g.state, "won")
            self.assertEqual(g.panel(g.won_at), (True, "", []))
            self.assertEqual(g.panel(g.won_at + 2.99), (True, "", []))
            self.assertEqual(g.panel(g.won_at + 3), (True, "КОНЕЦ ИГРЫ", []))

    def test_one_kind_fails_and_retry_only_fresh_kinds(self):
        g = MahoragaGame()
        combo(g, [V] * 10)
        self.assertEqual(g.slash_immune, {V})
        self.assertEqual(g.state, "playing")
        retry = g.retry_at
        self.assertAlmostEqual(retry, 7.4)
        self.assertFalse(g.slash(H, retry - 0.01))
        self.assertFalse(g.slash(V, retry))
        combo(g, [H, R, H, H, R] * 2, retry + 0.1)
        self.assertEqual(g.state, "won")

    def test_gap_of_three_seconds_fails_and_adapts_only_seen_types(self):
        g = MahoragaGame()
        g.slash(V, 1)
        g.slash(H, 1.5)
        g.tick(4.49)
        self.assertEqual(len(g.slash_combo), 2)
        g.tick(4.5)
        self.assertEqual(g.slash_immune, {H, V})
        self.assertEqual(g.retry_at, 5.5)
        combo(g, [R, L, R, L, R] * 2, 5.5, interval=2.0)
        self.assertEqual(g.state, "won")

    def test_simultaneous_events_do_not_count_twice(self):
        g = MahoragaGame()
        self.assertTrue(g.slash(H, 2))
        self.assertFalse(g.slash(V, 2))
        self.assertEqual(g.slash_combo, [H])

    def test_three_immune_types_accelerate_domain_countdown(self):
        g = MahoragaGame()
        combo(g, [V, H], 1)
        g.tick(g.last_slash + 3)
        g.slash(R, g.retry_at)
        g.tick(g.last_slash + 3)
        self.assertEqual(g.slash_immune, {V, H, R})
        self.assertIsNotNone(g.domain_adapt_at)
        self.assertIn("Адаптация к территории: 10 с", g.panel(g.domain_adapt_at - 10)[2])
        self.assertTrue(g.domain(g.domain_adapt_at - 0.01))
        self.assertEqual(g.state, "won")

    def test_domain_after_countdown_is_immune(self):
        g = MahoragaGame()
        combo(g, [H, V], 1)
        g.tick(g.last_slash + 3)
        combo(g, [R] * 10, g.retry_at)
        g.tick(g.domain_adapt_at)
        self.assertTrue(g.domain_immune)
        self.assertFalse(g.domain(g.domain_adapt_at))
        self.assertEqual(g.state, "playing")

    def test_fourth_type_never_auto_immune(self):
        g = MahoragaGame()
        combo(g, [H, V, R], 1)
        g.tick(g.last_slash + 3)
        self.assertEqual(g.slash_immune, {H, V, R})
        self.assertTrue(g.slash(L, g.retry_at))
        g.tick(g.last_slash + 3)
        self.assertEqual(g.slash_immune, set(SLASH_TYPES))
        self.assertIsNone(g.retry_at)

    def test_independent_immunity_across_multiple_retries(self):
        g = MahoragaGame()
        g.slash(V, 1)
        g.tick(4)
        self.assertEqual(g.slash_immune, {V})
        self.assertFalse(g.slash(H, 4.99))
        g.slash(H, 5)
        g.tick(8)
        self.assertEqual(g.slash_immune, {V, H})
        combo(g, [R, L] * 5, 9)
        self.assertEqual(g.state, "won")

    def test_first_slash_starts_20_second_domain_countdown(self):
        g = MahoragaGame()
        self.assertIsNone(g.domain_adapt_at)
        g.slash(V, 10)
        self.assertEqual(g.domain_adapt_at, 30)
        self.assertIn("Адаптация к территории: 20 с", g.panel(10)[2])
        g.tick(13)
        self.assertEqual(g.domain_adapt_at, 30)
        self.assertFalse(g.domain_immune)
        g.tick(30)
        self.assertTrue(g.domain_immune)

    def test_accelerated_countdown_never_extends_original_deadline(self):
        g = MahoragaGame()
        g.slash(V, 1)
        g.tick(4)
        g.slash(H, 14)
        g.slash(R, 15)
        g.tick(18)
        self.assertEqual(g.slash_immune, {V, H, R})
        self.assertEqual(g.domain_adapt_at, 21)
        g.tick(41)
        self.assertTrue(g.domain_immune)

    def test_ashura_timing_starts_after_flash(self):
        for finish in (6, 15.99, 16):
            g = MahoragaGame()
            self.assertTrue(g.ashura(False, 1, 6))
            self.assertEqual(g.ashura_until, 16)
            self.assertFalse(g.ashura(False, 5.99, 10.99))
            self.assertTrue(g.ashura(False, finish, finish + 5))
            self.assertEqual(g.state, "won")

    def test_ashura_timeout_immunity_applies_even_to_boost(self):
        g = MahoragaGame()
        g.ashura(False, 1, 6)
        g.tick(16.01)
        self.assertTrue(g.ashura_immune)
        self.assertFalse(g.ashura(True, 17, 22))
        self.assertEqual(g.state, "playing")

    def test_boost_and_domain_immediate_win(self):
        g = MahoragaGame()
        g.ashura(True, 1, 6)
        self.assertEqual(g.state, "won")
        g.reset()
        self.assertTrue(g.domain(1))
        self.assertEqual(g.state, "won")

    def test_loss_when_all_immune_and_restart(self):
        g = MahoragaGame()
        g.ashura(False, 1, 6)
        g.tick(16.1)
        combo(g, [H, V], 17)
        g.tick(g.last_slash + 3)
        g.slash(R, g.retry_at)
        g.tick(g.last_slash + 3)
        g.slash(L, g.retry_at)
        g.tick(g.last_slash + 3)
        g.tick(g.domain_adapt_at)
        self.assertEqual(g.state, "lost")
        self.assertEqual(g.panel(100)[1], "КОНЕЦ ИГРЫ")
        self.assertFalse(g.ashura(True, 100, 105))
        g.reset()
        self.assertEqual(g.state, "playing")
        self.assertFalse(g.slash_immune or g.domain_immune or g.ashura_immune)

    def test_display_keeps_camera_and_black_victory_panel(self):
        g = MahoragaGame()
        panel = CharacterPanel()
        camera = np.full((480, 640, 3), 128, np.uint8)
        original = panel.compose(camera, g, 0)
        left_width = original.shape[1] - 640
        g.domain(1)
        won = panel.compose(camera, g, 3.9)
        self.assertFalse(won[:, :left_width].any())
        self.assertTrue(np.array_equal(won[:, left_width:], camera))
        end = panel.compose(camera, g, 4)
        self.assertTrue(end[:, :left_width].any())
        self.assertTrue(np.array_equal(end[:, left_width:], camera))

    def test_motion_event_emitted_once_not_every_label_frame(self):
        motion = MotionSlash()
        for i in range(4):
            motion.observe("Left", (i * 0.06, 0), 1 + i * 0.04, 0.2)
        events = motion.consume_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0][0], H)
        self.assertEqual(motion.consume_events(), [])


if __name__ == "__main__":
    unittest.main()
