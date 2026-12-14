import unittest
import numpy as np
from display_panel import CharacterPanel
from game_mode import CLASSIC, FULL_BODY, game_mode_choice, scoring_sprite, face_offset
from arcade_hazards import overlap_score


class TestGameMode(unittest.TestCase):
    def test_selection_buttons_and_languages(self):
        panel = CharacterPanel()
        camera = np.full((240, 320, 3), 80, np.uint8)
        panel.language_menu(camera)
        ru = panel.mode_menu(camera, "ru")
        self.assertEqual(set(panel._buttons), {CLASSIC, FULL_BODY})
        for mode, (x0, y0, x1, y1) in panel._buttons.items():
            self.assertEqual(panel.button_at((x0 + x1) // 2, (y0 + y1) // 2), mode)
            self.assertEqual(game_mode_choice(255, mode), mode)
        en = panel.mode_menu(camera, "en")
        self.assertFalse(np.array_equal(ru, en))
        self.assertTrue(np.all(camera == 80))
        self.assertEqual(game_mode_choice(ord("1")), CLASSIC)
        self.assertEqual(game_mode_choice(ord("2")), FULL_BODY)
        self.assertIsNone(game_mode_choice(255, "en"))

    def test_full_frame_uniform_overlap(self):
        person = np.zeros((100, 100), np.float32)
        person[5:95, 40:60] = 1
        top = np.zeros_like(person, dtype=bool)
        top[5:15] = True
        bottom = np.zeros_like(person, dtype=bool)
        bottom[85:95] = True
        decal = np.zeros_like(person, dtype=np.uint8)
        decal[5:15, 40:60] = 255
        self.assertEqual(overlap_score(person, top, scoring_sprite(CLASSIC, decal)), 10)
        self.assertEqual(
            overlap_score(person, top, scoring_sprite(FULL_BODY, decal)),
            overlap_score(person, bottom, scoring_sprite(FULL_BODY, decal)),
        )

    def test_face_decal_offset_scales_with_distance(self):
        points = np.float32([[10, 10], [30, 10], [20, 40]])
        classic = face_offset(points, 0, -15, CLASSIC)
        full = face_offset(points, 0, -15, FULL_BODY)
        np.testing.assert_allclose(classic[:, 1] - points[:, 1], -15)
        np.testing.assert_allclose(full[:, 1] - points[:, 1], -3)
        np.testing.assert_allclose(full[1] - full[0], points[1] - points[0])
