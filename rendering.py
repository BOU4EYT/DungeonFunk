"""Reusable rendering resources shared by the game and touch UI."""

from __future__ import annotations

from functools import lru_cache

import pygame


@lru_cache(maxsize=16)
def cached_font(size: int) -> pygame.font.Font:
    return pygame.font.Font(None, size)


@lru_cache(maxsize=16)
def cached_overlay(
    size: tuple[int, int],
    color: tuple[int, int, int, int],
) -> pygame.Surface:
    surface = pygame.Surface(size, pygame.SRCALPHA)
    surface.fill(color)
    return surface


@lru_cache(maxsize=512)
def cached_text(
    font: pygame.font.Font,
    text: str,
    color: tuple[int, int, int],
) -> pygame.Surface:
    return font.render(text, True, color)
