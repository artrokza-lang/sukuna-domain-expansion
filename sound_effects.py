"""Non-blocking, preloaded sounds for virtual game events."""

from pathlib import Path
from game_config import (
    PLAYER_SLASH_VOLUME,
    MAHORAGA_VOLUME,
    WHEEL_VOLUME,
    ARROW_VOLUME,
    EXPLOSION_VOLUME,
)

SOUNDS = {
    "player_slash": ("01_sukuna_slash.mp3", PLAYER_SLASH_VOLUME),
    "mahoraga_line": ("01_sukuna_slash.mp3", MAHORAGA_VOLUME),
    "mahoraga_zone": ("02_punch.mp3", MAHORAGA_VOLUME),
    "adaptation": ("03_wheel_creak.mp3", WHEEL_VOLUME),
    "arrow": ("04_ashura_arrow.mp3", ARROW_VOLUME),
    "explosion": ("05_ashura_explosion.mp3", EXPLOSION_VOLUME),
}


class GameSounds:
    def __init__(self):
        self.sounds = {}
        self.mixer = None
        try:
            from pygame import mixer

            mixer.init()
            self.mixer = mixer
            mixer.set_num_channels(16)
            for name, (filename, volume) in SOUNDS.items():
                # WAV copies of the supplied MP3 clips avoid SDL codec differences.
                path = Path(__file__).with_name("sounds") / filename
                sound = mixer.Sound(str(path.with_suffix(".wav")))
                sound.set_volume(volume)
                self.sounds[name] = sound
        except Exception as exc:
            print("Звук недоступен / Audio unavailable:", exc)

    def play(self, event):
        sound = self.sounds.get(event)
        if sound is not None:
            sound.play()

    def close(self):
        if self.mixer is not None:
            self.mixer.quit()

    def set_master(self, value):
        for event, sound in self.sounds.items():
            sound.set_volume(SOUNDS[event][1] * value)


def adaptation_state(game):
    return (
        frozenset(game.slash_immune)
        | ({"domain"} if game.domain_immune else set())
        | ({"ashura"} if game.ashura_immune else set())
    )


def check_adaptation(game, previous, play):
    current = adaptation_state(game)
    if current - previous:
        play("adaptation")
    return current


def zone_sound(zone, play):
    play("mahoraga_line" if zone.kind == "line" else "mahoraga_zone")
