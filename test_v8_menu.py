import unittest
from pathlib import Path
import numpy as np
from pause_state import GameClock, PauseBudget
from menu_ui import MenuUI
from menu_data import GUIDE, menu_text
from voice_module import match_command, VOICE_MENU_KEYS
from localization import TEXT, JA
from mahoraga_game import MahoragaGame
from domain_timer import DomainTimer


class TestV8(unittest.TestCase):
    def test_pause_clock_and_adaptation(self):
        t = [100.0]
        clock = GameClock(lambda: t[0])
        budget = PauseBudget()
        game = MahoragaGame()
        game.slash("HORIZONTAL SLASH", clock.now())
        domain = DomainTimer(duration=20)
        domain.activate(clock.now(), True)
        self.assertTrue(budget.open(clock.now()))
        clock.pause()
        t[0] += 300
        self.assertEqual(clock.now(), 100)
        game.tick(clock.now())
        self.assertTrue(domain.active(clock.now()))
        self.assertFalse(game.domain_immune)
        self.assertFalse(budget.resume())
        clock.resume()
        t[0] += 1
        self.assertEqual(clock.now(), 101)
        self.assertTrue(budget.open(clock.now()))
        clock.pause()
        t[0] += 90
        self.assertTrue(budget.resume())
        clock.resume()
        self.assertTrue(budget.adapted)
        self.assertFalse(budget.open(clock.now()))
        self.assertGreater(budget.notice_until, clock.now())
        self.assertFalse(budget.resume())
        budget.reset()
        self.assertTrue(budget.open(clock.now()))

    def test_three_languages_voice_and_ui(self):
        self.assertEqual(set(TEXT), set(JA))
        for lang in ("ru", "en", "ja"):
            for key in VOICE_MENU_KEYS:
                self.assertEqual(match_command(menu_text(lang, key), lang), key, (lang, key))
            self.assertEqual(match_command(menu_text(lang, "domain"), lang), "domain")
            self.assertEqual(match_command(menu_text(lang, "ashura"), lang), "ashura")
            ui = MenuUI()
            canvas = np.zeros((480, 1120, 3), np.uint8)
            for screen in ("language", "main", "mode", "paused", "settings"):
                out = ui.render(canvas, screen, lang)
                self.assertEqual(out.shape, canvas.shape)
                for key, (a, b, c, d) in ui.buttons.items():
                    self.assertEqual(ui.hit((a + c) // 2, (b + d) // 2), key)
            for page in range(len(GUIDE[lang])):
                self.assertEqual(ui.render(canvas, "guide", lang, page, "mode").shape, canvas.shape)
                self.assertIn("begin", ui.buttons)
            ui.pause_button(canvas.copy(), lang)
            self.assertIn("pause", ui.buttons)
        self.assertEqual(match_command("領域 展開", "ja"), "domain")
        self.assertIsNone(match_command("please exit game later", "en"))

    def test_bundled_models(self):
        base = Path(__file__).with_name("models")
        for name in (
            "vosk-model-small-ru-0.22",
            "vosk-model-small-en-us-0.15",
            "vosk-model-small-ja-0.22",
        ):
            model = base / name
            self.assertGreater((model / "am" / "final.mdl").stat().st_size, 1000000)
            self.assertTrue((model / "conf").is_dir())
            self.assertTrue((model / "graph").is_dir())
