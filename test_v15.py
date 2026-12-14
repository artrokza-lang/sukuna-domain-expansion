"""Regression tests for the new guide and the display-only hot path."""

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from domain_scene import clean_silhouette, light_profile
from frame_pipeline import FrameVision
from game_mode import CLASSIC, FULL_BODY
from mahoraga_game import DOMAIN_FIRST_SLASH_SECONDS, MahoragaGame
from menu_data import GUIDE, GUIDE_IMAGES
from menu_ui import MenuUI, guide_illustration
from scenery import compose_player


class V15Tests(unittest.TestCase):
    def test_illustrated_guide_and_text_only_boost(self):
        self.assertEqual(GUIDE_IMAGES, {3: "ashura.png", 4: "domain.png"})
        self.assertNotIn(5, GUIDE_IMAGES)
        canvas = np.zeros((480, 1120, 3), dtype=np.uint8)
        for lang in ("ru", "en", "ja"):
            self.assertEqual(len(GUIDE[lang]), 9)
            ui = MenuUI()
            for page in (3, 4):
                self.assertEqual(ui.render(canvas, "guide", lang, page).shape, canvas.shape)
            self.assertEqual(ui.render(canvas, "guide", lang, 5).shape, canvas.shape)
        im = guide_illustration("ashura.png", 480, 300)
        self.assertIs(im, guide_illustration("ashura.png", 480, 300))

    def test_shared_camera_input_and_lazy_segmentation(self):
        frame = np.zeros((50, 50, 3), np.uint8)
        mask = np.ones((50, 50), np.float32)
        segmentor = Mock()
        segmentor.process.return_value = SimpleNamespace(segmentation_mask=mask)
        converter = Mock(side_effect=lambda image, code: image[:, :, ::-1].copy())
        fake_cv = SimpleNamespace(cvtColor=converter, COLOR_BGR2RGB=1)
        with patch.dict(sys.modules, {"cv2": fake_cv}):
            vision = FrameVision(frame, segmentor)
            segmentor.process.assert_not_called()
            self.assertFalse(vision.rgb.flags.writeable)
            self.assertIs(vision.camera_mask(), mask)
            self.assertIs(vision.camera_mask(), mask)
            segmentor.process.assert_called_once_with(vision.rgb)
            converter.assert_called_once()
            self.assertTrue(frame.flags.writeable)
            segmentor.process.reset_mock()
            segmentor.process.side_effect = RuntimeError("unavailable")
            vision = FrameVision(frame, segmentor)
            self.assertIsNone(vision.camera_mask())
            self.assertIsNone(vision.camera_mask())
            segmentor.process.assert_called_once()

    def test_fast_binary_composition_equals_previous_pixels(self):
        rng = np.random.default_rng(8)
        frame = rng.integers(0, 256, (80, 120, 3), dtype=np.uint8)
        background = rng.integers(0, 256, frame.shape, dtype=np.uint8)
        mask = rng.random(frame.shape[:2], dtype=np.float32)
        mask[10:60, 30:80] = 0.98
        mask[0, 0] = np.nan
        a = clean_silhouette(mask)[..., None]
        for mode in (CLASSIC, FULL_BODY):
            for active in (False, True):
                lit = np.minimum(frame * light_profile(mask, mode), 255.0) if active else frame
                old = (lit * a + background * (1 - a)).astype(np.uint8)
                new = compose_player(frame, mask, background, domain_active=active, mode=mode)
                np.testing.assert_array_equal(old, new)
        np.testing.assert_array_equal(compose_player(frame, None, background), background)

    def test_domain_adaptation_boundary(self):
        self.assertEqual(DOMAIN_FIRST_SLASH_SECONDS, 20)
        g = MahoragaGame()
        g.slash("HORIZONTAL SLASH", 1)
        self.assertTrue(g.domain(20.999))
        g = MahoragaGame()
        g.slash("HORIZONTAL SLASH", 1)
        self.assertFalse(g.domain(21))
        self.assertTrue(g.domain_immune)
