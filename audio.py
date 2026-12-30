"""Small procedural sound effects without bundled audio assets."""

from __future__ import annotations

import math
import warnings
from array import array

import pygame


def _tone(frequency: float, duration: float, volume: float = 0.18) -> pygame.mixer.Sound:
    sample_rate = 22050
    samples = array("h")
    for index in range(round(sample_rate * duration)):
        progress = index / (sample_rate * duration)
        envelope = min(1.0, progress * 18, (1.0 - progress) * 12)
        value = math.sin(2 * math.pi * frequency * index / sample_rate)
        samples.append(round(32767 * volume * envelope * value))
    return pygame.mixer.Sound(buffer=samples.tobytes())


class SoundEffects:
    def __init__(self) -> None:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
        self.beat = _tone(880, 0.045)
        self.hit = _tone(440, 0.07, 0.22)
        self.pickup = _tone(1320, 0.11, 0.2)

    @classmethod
    def optional(cls) -> SoundEffects | None:
        try:
            return cls()
        except pygame.error as error:
            warnings.warn(f"Audio is unavailable; continuing without sound: {error}")
            return None

    def play_beat(self) -> None:
        self.beat.play()

    def play_hit(self) -> None:
        self.hit.play()

    def play_pickup(self) -> None:
        self.pickup.play()
