import unittest
import numpy as np
from domain_scene import compose_domain, shrine_layers, light_profile, clean_silhouette
from game_mode import CLASSIC, FULL_BODY


class TestDomainScene(unittest.TestCase):
    def setUp(self):
        self.frame = np.full((480, 640, 3), 150, np.uint8)
        self.mask = np.zeros((480, 640), np.float32)
        self.mask[24:465, 280:360] = 1

    def test_sitting_black_background_and_light_band(self):
        out = compose_domain(self.frame, self.mask, CLASSIC)
        self.assertTrue(np.all(out[:, 100] == 0))
        self.assertLess(out[70, 320, 0], out[265, 320, 0])
        self.assertLess(out[125, 320, 0], out[265, 320, 0])
        self.assertLess(out[450, 320, 0], out[265, 320, 0])

    def test_shrine_background_and_clear_contour(self):
        bg = shrine_layers(640, 480)
        self.assertIs(bg, shrine_layers(640, 480))
        self.mask[250, 265:280] = 0.55
        self.mask[250, 270] = 0.95
        out = compose_domain(self.frame, self.mask, FULL_BODY)
        np.testing.assert_array_equal(out[:, 100], bg[:, 100])
        self.assertLess(out[70, 320, 0], out[240, 320, 0])
        np.testing.assert_array_equal(out[250, 265:281], bg[250, 265:281])
        self.assertGreater(clean_silhouette(self.mask)[250, 320], 0)
        self.assertTrue(np.all(self.frame == 150))

    def test_no_segmentation_no_real_background(self):
        self.assertFalse(compose_domain(self.frame, None, CLASSIC).any())
        np.testing.assert_array_equal(
            compose_domain(self.frame, None, FULL_BODY), shrine_layers(640, 480)
        )
        self.assertTrue(np.isfinite(light_profile(np.zeros_like(self.mask), CLASSIC)).all())
