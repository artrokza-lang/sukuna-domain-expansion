import math
import sys
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch
import numpy as np
from motion_slash import MotionSlash, gesture_coordinates
from game_mode import FULL_BODY
from virtual_gestures import palms_near
from ashura_module import AshuraArrow
from arcade_hazards import ArcadeHazards, Zone
from mahoraga_game import MahoragaGame
from sound_effects import GameSounds, SOUNDS, adaptation_state, check_adaptation, zone_sound


def pose(points, world=None):
    def landmarks(values):
        return NS(
            landmark=[
                NS(
                    x=values.get(i, (0, 0, 0))[0],
                    y=values.get(i, (0, 0, 0))[1],
                    z=values.get(i, (0, 0, 0))[2],
                    visibility=1 if i in values else 0,
                )
                for i in range(33)
            ]
        )

    return NS(
        pose_landmarks=landmarks(points),
        pose_world_landmarks=landmarks(world) if world is not None else None,
    )


class TestV7(unittest.TestCase):
    def test_body_local_gesture_translation_scale_and_rotation(self):
        p = {
            11: (0.6, 0.3, 0),
            12: (0.4, 0.3, 0),
            23: (0.57, 0.6, 0),
            24: (0.43, 0.6, 0),
            13: (0.62, 0.45, 0),
            15: (0.63, 0.58, 0),
            14: (0.38, 0.45, 0),
            16: (0.37, 0.58, 0),
        }
        a = gesture_coordinates(pose(p, p))
        self.assertEqual(len(a), 2)
        rot = np.array([[0.5, 0, 0.866], [0, 1, 0], [-0.866, 0, 0.5]])
        moved = {
            i: tuple(1.7 * rot @ np.array(v) + np.array([0.25, 0.04, -0.3])) for i, v in p.items()
        }
        b = gesture_coordinates(pose(p, moved))
        for k in a:
            np.testing.assert_allclose(a[k], b[k], atol=1e-5)
        s = MotionSlash()
        for i in range(7):
            s.update(None, pose(p, moved if i % 2 else p), i * 0.05, mode=FULL_BODY)
        self.assertEqual(s.consume_events(), [])

    def test_virtual_pointer_intentional_motion_registers(self):
        p = {
            11: (0.6, 0.3, 0),
            12: (0.4, 0.3, 0),
            23: (0.57, 0.6, 0),
            24: (0.43, 0.6, 0),
            13: (0.62, 0.45, 0),
            15: (0.63, 0.58, 0),
        }
        s = MotionSlash()
        for i in range(5):
            q = dict(p)
            q[15] = (0.63 - i * 0.045, 0.58, 0)
            q[13] = (0.62 - i * 0.02, 0.45, 0)
            s.update(None, pose(q), i * 0.05, mode=FULL_BODY)
        self.assertTrue(s.consume_events())

    def test_full_seal_close_and_far(self):
        p = {11: (0.6, 0.3, 0), 12: (0.4, 0.3, 0), 15: (0.49, 0.45, 0), 16: (0.51, 0.45, 0)}
        self.assertTrue(palms_near(None, pose(p), 640, 480))
        p[16] = (0.3, 0.45, 0)
        self.assertFalse(palms_near(None, pose(p), 640, 480))

    def test_full_ashura_without_finger_tracking(self):
        p = {
            0: (0.5, 0.25, 0),
            11: (0.6, 0.4, 0.06),
            12: (0.4, 0.4, -0.06),
            13: (0.67, 0.4, -0.03),
            15: (0.77, 0.4, -0.15),
            16: (0.51, 0.25, 0),
        }
        app = AshuraArrow()
        app.arm(0)
        frame = np.zeros((480, 640, 3), np.uint8)
        app.update(frame, None, 0.1, pose_result=pose(p), mode=FULL_BODY)
        app.update(frame, None, 0.4, pose_result=pose(p), mode=FULL_BODY)
        self.assertEqual(app.state, "ready")
        self.assertIsNotNone(app.sprite_points)

    def test_audio_routing_and_adaptation(self):
        mock = MagicMock()
        with patch.dict(sys.modules, {"pygame": NS(mixer=mock)}):
            audio = GameSounds()
            self.assertEqual(set(audio.sounds), set(SOUNDS))
            self.assertEqual(mock.Sound.call_count, 6)
            for name, (filename, _) in SOUNDS.items():
                p = Path(__file__).with_name("sounds") / filename
                self.assertTrue(p.is_file())
                with wave.open(str(p.with_suffix(".wav")), "rb") as wav:
                    self.assertGreater(wav.getnframes(), 0)
                    self.assertEqual(wav.getsampwidth(), 2)
            audio.play("arrow")
            mock.Sound.return_value.play.assert_called_once()
            audio.close()
        game = MahoragaGame()
        heard = []
        prev = adaptation_state(game)
        game.domain_immune = True
        prev = check_adaptation(game, prev, heard.append)
        prev = check_adaptation(game, prev, heard.append)
        self.assertEqual(heard, ["adaptation"])
        zone_sound(Zone("line", (0.5, 0.5, 0)), heard.append)
        for kind in ("circle", "half", "full"):
            zone_sound(Zone(kind, ()), heard.append)
        self.assertEqual(
            heard[1:], ["mahoraga_line", "mahoraga_zone", "mahoraga_zone", "mahoraga_zone"]
        )

    def test_resolved_zone_audio_once(self):
        h = ArcadeHazards(0)
        h.zone = Zone("full", ())
        h.warning_start = 0
        h.warning_end = 3
        heard = []
        h.update(2, mask_provider=lambda: np.ones((10, 10)), on_resolve=heard.append)
        h.update(3, mask_provider=lambda: np.ones((10, 10)), on_resolve=heard.append)
        h.update(3.1, mask_provider=lambda: np.ones((10, 10)), on_resolve=heard.append)
        self.assertEqual(len(heard), 1)
