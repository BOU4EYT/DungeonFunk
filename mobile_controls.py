"""Touch input helpers for the Android build."""

from __future__ import annotations

import pygame

from rendering import cached_text


WIDTH = 960
HEIGHT = 640
DASH_BUTTON = pygame.Rect(WIDTH - 224, HEIGHT - 164, 84, 84)
PAUSE_BUTTON = pygame.Rect(14, 88, 72, 48)
INVENTORY_BUTTON = pygame.Rect(96, 88, 72, 48)
RESTART_BUTTON = pygame.Rect(WIDTH // 2 - 110, HEIGHT // 2 + 56, 220, 56)


def touch_position(
    normalized: tuple[float, float],
    window_size: tuple[int, int] = (WIDTH, HEIGHT),
    logical_size: tuple[int, int] = (WIDTH, HEIGHT),
) -> tuple[int, int]:
    window_width, window_height = window_size
    logical_width, logical_height = logical_size
    scale = min(window_width / logical_width, window_height / logical_height)
    viewport_width = logical_width * scale
    viewport_height = logical_height * scale
    offset_x = (window_width - viewport_width) / 2
    offset_y = (window_height - viewport_height) / 2
    x = (normalized[0] * window_width - offset_x) / scale
    y = (normalized[1] * window_height - offset_y) / scale
    return (
        max(0, min(logical_width, round(x))),
        max(0, min(logical_height, round(y))),
    )


class MobileControls:
    """Track independent touch points for movement and aim-and-fire."""

    def __init__(self) -> None:
        self.fingers: dict[int, tuple[str, pygame.Vector2]] = {}
        self.move_finger: int | None = None
        self.aim_finger: int | None = None
        self.move_origin = pygame.Vector2(110, HEIGHT - 120)
        self.overlay: pygame.Surface | None = None

    def finger_down(
        self,
        finger_id: int,
        position: tuple[int, int],
        *,
        game_over: bool = False,
    ) -> str | None:
        point = pygame.Vector2(position)
        if game_over and RESTART_BUTTON.collidepoint(point):
            return "restart"
        if DASH_BUTTON.collidepoint(point):
            return "dash"
        if INVENTORY_BUTTON.collidepoint(point):
            return "inventory"
        if PAUSE_BUTTON.collidepoint(point):
            return "pause"

        if point.x < WIDTH / 2 and point.y >= HEIGHT - 240:
            if self.move_finger is None:
                self.move_finger = finger_id
                self.move_origin = point
                self.fingers[finger_id] = ("move", point)
            return None

        if point.x >= WIDTH / 2 and point.y >= 72 and self.aim_finger is None:
            self.aim_finger = finger_id
            self.fingers[finger_id] = ("aim", point)
        return None

    def finger_motion(self, finger_id: int, position: tuple[int, int]) -> None:
        if finger_id in self.fingers:
            kind, _ = self.fingers[finger_id]
            self.fingers[finger_id] = (kind, pygame.Vector2(position))

    def finger_up(self, finger_id: int) -> None:
        active = self.fingers.pop(finger_id, None)
        if active is None:
            return
        if active[0] == "move":
            self.move_finger = None
        elif active[0] == "aim":
            self.aim_finger = None

    def movement(self) -> pygame.Vector2:
        if self.move_finger not in self.fingers:
            return pygame.Vector2()
        offset = self.fingers[self.move_finger][1] - self.move_origin
        if offset.length() > 64:
            offset.scale_to_length(64)
        return offset / 64

    @property
    def firing(self) -> bool:
        return self.aim_finger in self.fingers

    def aim_position(self) -> tuple[int, int] | None:
        if self.aim_finger not in self.fingers:
            return None
        position = self.fingers[self.aim_finger][1]
        return round(position.x), round(position.y)

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        *,
        game_over: bool = False,
    ) -> None:
        if game_over:
            pygame.draw.rect(surface, (35, 48, 65), RESTART_BUTTON, border_radius=10)
            pygame.draw.rect(surface, (108, 225, 203), RESTART_BUTTON, 2, border_radius=10)
            text = cached_text(font, "TAP TO RESTART", (229, 236, 245))
            surface.blit(text, text.get_rect(center=RESTART_BUTTON.center))
            return

        if self.overlay is None or self.overlay.get_size() != surface.get_size():
            self.overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay = self.overlay
        overlay.fill((0, 0, 0, 0))
        move_origin = self.move_origin if self.move_finger is not None else (110, HEIGHT - 120)
        pygame.draw.circle(overlay, (176, 205, 222, 48), move_origin, 58, 3)
        thumb = move_origin
        if self.move_finger in self.fingers:
            thumb = self.fingers[self.move_finger][1]
        pygame.draw.circle(overlay, (176, 205, 222, 110), thumb, 26)

        aim_center = (WIDTH - 110, HEIGHT - 120)
        pygame.draw.circle(overlay, (255, 211, 108, 72), aim_center, 45, 3)
        pygame.draw.circle(overlay, (255, 211, 108, 90), aim_center, 31)
        for rect, label in (
            (DASH_BUTTON, "DASH"),
            (INVENTORY_BUTTON, "BAG"),
            (PAUSE_BUTTON, "PAUSE"),
        ):
            pygame.draw.rect(overlay, (35, 48, 65, 210), rect, border_radius=10)
            pygame.draw.rect(overlay, (108, 225, 203, 220), rect, 2, border_radius=10)
            text = cached_text(font, label, (229, 236, 245))
            overlay.blit(text, text.get_rect(center=rect.center))
        fire_label = cached_text(font, "AIM + FIRE", (229, 236, 245))
        overlay.blit(fire_label, fire_label.get_rect(center=aim_center))
        surface.blit(overlay, (0, 0))
