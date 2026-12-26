"""Player controls and placeholder rendering for DungeonFunk."""

from __future__ import annotations

import math

import pygame


class Bullet:
    """A small player projectile."""

    SPEED = 720.0
    RADIUS = 4
    DAMAGE = 1
    LIFETIME = 1.1

    def __init__(
        self,
        position: pygame.Vector2,
        direction: pygame.Vector2,
        damage: int = DAMAGE,
    ) -> None:
        self.position = pygame.Vector2(position)
        self.velocity = direction.normalize() * self.SPEED
        self.damage = damage
        self.lifetime = self.LIFETIME

    def update(self, dt: float) -> None:
        self.position += self.velocity * dt
        self.lifetime -= dt

    @property
    def alive(self) -> bool:
        return self.lifetime > 0

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.circle(surface, (255, 226, 145), self.position, self.RADIUS)
        pygame.draw.circle(surface, (255, 250, 216), self.position, 2)


class Player:
    """Responsive player movement, mouse aiming, shooting, health, and dash."""

    RADIUS = 16
    MOVE_SPEED = 245.0
    ACCELERATION = 1900.0
    FRICTION = 2100.0
    MAX_HEALTH = 5
    FIRE_INTERVAL = 0.19
    DASH_SPEED = 760.0
    DASH_DURATION = 0.14
    DASH_COOLDOWN = 0.9
    DASH_INVULNERABILITY = 0.16
    HIT_INVULNERABILITY = 0.65

    def __init__(self, position: tuple[float, float]) -> None:
        self.position = pygame.Vector2(position)
        self.velocity = pygame.Vector2()
        self.facing = pygame.Vector2(1, 0)
        self.max_health = self.MAX_HEALTH
        self.health = self.max_health
        self.fire_cooldown = 0.0
        self.dash_cooldown = 0.0
        self.dash_timer = 0.0
        self.dash_direction = pygame.Vector2()
        self.invulnerability_timer = 0.0
        self.damage_flash = 0.0
        self.weapon_damage = 1
        self.fire_interval = self.FIRE_INTERVAL
        self.dash_cooldown_reduction = 0.0

    @property
    def alive(self) -> bool:
        return self.health > 0

    @property
    def is_dashing(self) -> bool:
        return self.dash_timer > 0

    @property
    def dash_ready(self) -> bool:
        return self.dash_cooldown <= 0

    @property
    def invulnerable(self) -> bool:
        return self.invulnerability_timer > 0

    def update(
        self,
        dt: float,
        move_direction: pygame.Vector2,
        mouse_position: tuple[int, int],
        bounds: pygame.Rect,
    ) -> None:
        mouse_direction = pygame.Vector2(mouse_position) - self.position
        if mouse_direction.length_squared() > 0:
            self.facing = mouse_direction.normalize()

        was_dashing = self.is_dashing
        self.fire_cooldown = max(0.0, self.fire_cooldown - dt)
        self.dash_cooldown = max(0.0, self.dash_cooldown - dt)
        self.dash_timer = max(0.0, self.dash_timer - dt)
        self.invulnerability_timer = max(0.0, self.invulnerability_timer - dt)
        self.damage_flash = max(0.0, self.damage_flash - dt)
        if was_dashing and not self.is_dashing and self.velocity.length() > self.MOVE_SPEED:
            self.velocity.scale_to_length(self.MOVE_SPEED)

        direction = pygame.Vector2(move_direction)
        if direction.length_squared() > 1:
            direction = direction.normalize()

        if self.is_dashing:
            self.velocity = self.dash_direction * self.DASH_SPEED
        elif self.alive:
            if direction.length_squared() > 0:
                self.velocity += direction * self.ACCELERATION * dt
                if self.velocity.length() > self.MOVE_SPEED:
                    self.velocity.scale_to_length(self.MOVE_SPEED)
            else:
                speed = self.velocity.length()
                if speed > 0:
                    self.velocity.scale_to_length(
                        max(0.0, speed - self.FRICTION * dt)
                    )
        else:
            self.velocity.update(0, 0)

        self.position += self.velocity * dt
        self.position.x = max(
            bounds.left + self.RADIUS, min(bounds.right - self.RADIUS, self.position.x)
        )
        self.position.y = max(
            bounds.top + self.RADIUS, min(bounds.bottom - self.RADIUS, self.position.y)
        )

    def try_dash(self, move_direction: pygame.Vector2) -> bool:
        if not self.alive or not self.dash_ready:
            return False

        direction = pygame.Vector2(move_direction)
        if direction.length_squared() == 0:
            direction = pygame.Vector2(self.facing)
        elif direction.length_squared() > 1:
            direction = direction.normalize()

        self.dash_direction = direction.normalize()
        self.dash_timer = self.DASH_DURATION
        self.dash_cooldown = max(
            0.35, self.DASH_COOLDOWN - self.dash_cooldown_reduction
        )
        self.invulnerability_timer = self.DASH_INVULNERABILITY
        return True

    def try_shoot(self, target: tuple[int, int]) -> Bullet | None:
        if not self.alive or self.fire_cooldown > 0:
            return None

        direction = pygame.Vector2(target) - self.position
        if direction.length_squared() == 0:
            direction = pygame.Vector2(self.facing)
        else:
            direction = direction.normalize()

        self.facing = direction
        self.fire_cooldown = self.fire_interval
        muzzle = self.position + direction * (self.RADIUS + 9)
        return Bullet(muzzle, direction, damage=self.weapon_damage)

    def take_damage(self, amount: int = 1) -> bool:
        if amount <= 0 or not self.alive or self.invulnerable:
            return False

        self.health = max(0, self.health - amount)
        self.invulnerability_timer = self.HIT_INVULNERABILITY
        self.damage_flash = 0.12
        return True

    def heal(self, amount: int) -> int:
        if amount <= 0 or not self.alive:
            return 0
        healed = min(amount, self.max_health - self.health)
        self.health += healed
        return healed

    def apply_loadout(
        self,
        *,
        weapon_damage: int,
        fire_interval: float,
        health_bonus: int,
        dash_cooldown_reduction: float,
    ) -> None:
        self.weapon_damage = max(1, weapon_damage)
        self.fire_interval = max(0.05, fire_interval)
        self.max_health = self.MAX_HEALTH + max(0, health_bonus)
        self.health = min(self.health, self.max_health)
        self.dash_cooldown_reduction = max(0.0, dash_cooldown_reduction)

    def draw(self, surface: pygame.Surface) -> None:
        center = (round(self.position.x), round(self.position.y))
        aim = self.facing
        perpendicular = pygame.Vector2(-aim.y, aim.x)

        pygame.draw.ellipse(
            surface,
            (12, 16, 25),
            pygame.Rect(center[0] - 15, center[1] + 10, 30, 11),
        )

        gun_start = self.position + aim * 5
        gun_end = self.position + aim * 28
        pygame.draw.line(surface, (25, 30, 45), gun_start, gun_end, 9)
        pygame.draw.line(surface, (105, 223, 204), gun_start, gun_end, 5)
        pygame.draw.circle(surface, (255, 228, 140), gun_end, 3)

        body_color = (255, 114, 132) if self.damage_flash > 0 else (108, 225, 203)
        pygame.draw.circle(surface, (27, 38, 56), center, self.RADIUS + 3)
        pygame.draw.circle(surface, body_color, center, self.RADIUS)
        pygame.draw.circle(
            surface,
            (233, 255, 239),
            self.position + aim * 7 + perpendicular * 4,
            3,
        )
        pygame.draw.circle(
            surface,
            (34, 54, 68),
            self.position + aim * 7 - perpendicular * 4,
            3,
        )

        if self.invulnerable and not self.is_dashing:
            pulse = 2 + round(2 * abs(math.sin(pygame.time.get_ticks() / 65)))
            pygame.draw.circle(
                surface,
                (255, 235, 155),
                center,
                self.RADIUS + pulse,
                2,
            )
