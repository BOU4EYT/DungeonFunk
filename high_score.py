"""Persistent local high-score storage."""

from __future__ import annotations

import json
import os
import warnings

import pygame


def _default_path() -> str:
    directory = pygame.system.get_pref_path("DungeonFunk", "DungeonFunk")
    return os.path.join(directory, "high_score.json")


def load_high_score(path: str | None = None) -> int:
    score_path = path or _default_path()
    try:
        with open(score_path, encoding="utf-8") as score_file:
            data = json.load(score_file)
    except FileNotFoundError:
        return 0
    except (OSError, json.JSONDecodeError) as error:
        warnings.warn(f"Could not read high score from {score_path}: {error}")
        return 0

    score = data.get("high_score") if isinstance(data, dict) else None
    if not isinstance(score, int) or isinstance(score, bool) or score < 0:
        warnings.warn(f"Invalid high score data in {score_path}; starting at zero.")
        return 0
    return score


def save_high_score(score: int, path: str | None = None) -> None:
    if score < 0:
        raise ValueError("High score cannot be negative.")
    score_path = path or _default_path()
    directory = os.path.dirname(score_path)
    os.makedirs(directory, exist_ok=True)
    temporary_path = f"{score_path}.tmp"
    try:
        with open(temporary_path, "w", encoding="utf-8") as score_file:
            json.dump({"high_score": score}, score_file)
        os.replace(temporary_path, score_path)
    except OSError as error:
        warnings.warn(f"Could not save high score to {score_path}: {error}")
        try:
            os.remove(temporary_path)
        except FileNotFoundError:
            pass


class BeatClock:
    """Provide a steady beat and timing window for score bonuses."""

    INTERVAL = 0.5
    WINDOW = 0.11

    def __init__(self) -> None:
        self.elapsed = 0.0
        self.last_beat = -1

    def update(self, dt: float) -> bool:
        self.elapsed += dt
        beat = int(self.elapsed / self.INTERVAL)
        if beat != self.last_beat:
            self.last_beat = beat
            return True
        return False

    @property
    def on_beat(self) -> bool:
        phase = self.elapsed % self.INTERVAL
        return min(phase, self.INTERVAL - phase) <= self.WINDOW

    @property
    def phase(self) -> float:
        return (self.elapsed % self.INTERVAL) / self.INTERVAL
