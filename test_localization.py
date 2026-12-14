import re
import unittest
import numpy as np
from localization import tr, label_text, draw_label, LABELS
from display_panel import CharacterPanel
from mahoraga_game import MahoragaGame, SLASH_TYPES
from arcade_hazards import ArcadeHazards


class TestLocalization(unittest.TestCase):
    def test_language_selection_click_targets(self):
        panel = CharacterPanel()
        camera = np.full((480, 640, 3), 80, np.uint8)
        result = panel.language_menu(camera)
        width = result.shape[1] - 640
        self.assertTrue(np.array_equal(result[:, width:], camera))
        for tag, box in panel._buttons.items():
            x0, y0, x1, y1 = box
            self.assertEqual(panel.button_at((x0 + x1) // 2, (y0 + y1) // 2), tag)
        self.assertEqual(set(panel._buttons), {"ru", "en"})
        panel.compose(camera, MahoragaGame(), 0, lang="en")
        self.assertFalse(panel._buttons)

    def test_game_status_english_and_russian(self):
        g = MahoragaGame()
        g.slash(next(iter(SLASH_TYPES)), 1)
        g.tick(4)
        for lang in ("ru", "en"):
            _, title, lines = g.panel(4, lang)
            self.assertFalse(title)
            self.assertGreater(len(lines), 2)
            alltext = " ".join(lines)
            self.assertEqual(bool(re.search("[А-Яа-яЁё]", alltext)), lang == "ru")
        g.ashura(False, 5, 10)
        self.assertIn("Second Ashura: 10 s", g.panel(10, "en")[2])
        g.lose_hp()
        self.assertEqual(g.panel(11, "en")[1], "GAME OVER")
        self.assertEqual(g.panel(11, "ru")[1], "КОНЕЦ ИГРЫ")

    def test_labels_render_both_languages(self):
        for label in LABELS:
            self.assertEqual(label_text("en", label), label)
            self.assertRegex(label_text("ru", label), "[А-Я]")
            left = np.zeros((240, 320, 3), np.uint8)
            right = left.copy()
            draw_label(left, label_text("ru", label))
            draw_label(right, label_text("en", label))
            self.assertTrue(left.any() and right.any())
            self.assertFalse(np.array_equal(left, right))

    def test_restart_buttons_and_health_change_language(self):
        panel = CharacterPanel()
        game = MahoragaGame()
        game.domain(1)
        camera = np.zeros((360, 640, 3), np.uint8)
        ru = panel.compose(camera, game, 4, lang="ru")
        en = panel.compose(camera, game, 4, lang="en")
        self.assertFalse(np.array_equal(ru, en))
        self.assertEqual(set(panel._buttons), {"adapted", "fresh"})
        nominal = ArcadeHazards(0)
        nominal.result = "Уклонился"
        nominal.result_until = 2
        ru = camera.copy()
        en = camera.copy()
        nominal.draw(ru, 1, "ru")
        nominal.draw(en, 1, "en")
        self.assertFalse(np.array_equal(ru, en))
