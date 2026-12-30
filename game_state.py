"""World entities and run state for DungeonFunk."""

from __future__ import annotations

import random
from dataclasses import dataclass

import pygame

from game_config import ACCENT, HEIGHT, WIDTH
from high_score import BeatClock
from inventory import Inventory, ItemCategory
from player import Bullet, Player
from rendering import cached_text


@dataclass
class Target:
    position: pygame.Vector2
    health: int = 3
    radius: int = 20
    hit_flash: float = 0.0

    def update(self, dt: float) -> None:
        self.hit_flash = max(0.0, self.hit_flash - dt)

    def hit(self, damage: int) -> None:
        if self.health > 0:
            self.health = max(0, self.health - damage)
            self.hit_flash = 0.08

    def draw(self, surface: pygame.Surface) -> None:
        if self.health <= 0:
            return
        center = round(self.position.x), round(self.position.y)
        pygame.draw.circle(surface, (12, 16, 25), (center[0], center[1] + 8), 23)
        pygame.draw.circle(surface, (69, 48, 71), center, self.radius + 3)
        body = (255, 188, 180) if self.hit_flash > 0 else (218, 112, 145)
        pygame.draw.circle(surface, body, center, self.radius)
        pygame.draw.circle(surface, (255, 211, 159), center, 5)
        for pip in range(self.health):
            pygame.draw.circle(
                surface,
                (246, 202, 138),
                (center[0] - 12 + pip * 12, center[1] - 30),
                3,
            )


@dataclass
class Pickup:
    position: pygame.Vector2
    item_id: str

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        colors = {
            "medkit": (255, 129, 154),
            "floor_snack": (255, 211, 108),
        }
        color = colors.get(self.item_id, ACCENT)
        center = round(self.position.x), round(self.position.y)
        pygame.draw.circle(surface, (12, 16, 25), (center[0], center[1] + 4), 13)
        pygame.draw.circle(surface, color, center, 10)
        label = cached_text(font, "+", (21, 26, 39))
        surface.blit(label, label.get_rect(center=center))


@dataclass
class Enemy:
    position: pygame.Vector2
    health: int = 3
    speed: float = 88.0
    radius: int = 17
    hit_flash: float = 0.0
    attack_cooldown: float = 0.0
    kind: str = "grunt"

    def update(self, dt: float, player: Player, bounds: pygame.Rect) -> None:
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        if self.health <= 0:
            return
        direction = player.position - self.position
        if direction.length_squared() > 0:
            distance = direction.length()
            if distance > self.radius + player.RADIUS - 4:
                self.position += direction.normalize() * self.speed * dt
        self.position.x = max(
            bounds.left + self.radius,
            min(bounds.right - self.radius, self.position.x),
        )
        self.position.y = max(
            bounds.top + self.radius,
            min(bounds.bottom - self.radius, self.position.y),
        )
        if self.position.distance_to(player.position) <= self.radius + player.RADIUS:
            if self.attack_cooldown <= 0 and player.take_damage():
                self.attack_cooldown = 0.8

    def hit(self, damage: int) -> None:
        if self.health > 0:
            self.health = max(0, self.health - damage)
            self.hit_flash = 0.08

    def draw(self, surface: pygame.Surface) -> None:
        if self.health <= 0:
            return
        center = (round(self.position.x), round(self.position.y))
        if self.kind == "boss":
            pygame.draw.circle(surface, (12, 16, 25), (center[0], center[1] + 10), 34)
            pygame.draw.circle(
                surface,
                (255, 188, 180) if self.hit_flash > 0 else (255, 211, 108),
                center,
                30,
            )
            pygame.draw.circle(surface, (91, 54, 92), center, 23)
            pygame.draw.rect(
                surface,
                (255, 211, 108),
                pygame.Rect(center[0] - 29, center[1] - 43, 58, 5),
                border_radius=2,
            )
            pygame.draw.circle(surface, (255, 245, 210), (center[0] - 9, center[1] - 5), 4)
            pygame.draw.circle(surface, (255, 245, 210), (center[0] + 9, center[1] - 5), 4)
            return
        pygame.draw.circle(surface, (12, 16, 25), (center[0], center[1] + 7), 20)
        body = (255, 188, 180) if self.hit_flash > 0 else (155, 97, 180)
        pygame.draw.circle(surface, (51, 35, 67), center, self.radius + 3)
        pygame.draw.circle(surface, body, center, self.radius)
        pygame.draw.circle(surface, (255, 211, 159), (center[0] - 6, center[1] - 2), 3)
        pygame.draw.circle(surface, (255, 211, 159), (center[0] + 6, center[1] - 2), 3)
        pygame.draw.line(
            surface,
            (67, 42, 78),
            (center[0] - 7, center[1] + 7),
            (center[0] + 7, center[1] + 7),
            3,
        )


@dataclass
class Particle:
    position: pygame.Vector2
    velocity: pygame.Vector2
    lifetime: float
    color: tuple[int, int, int]
    radius: float

    def update(self, dt: float) -> None:
        self.position += self.velocity * dt
        self.velocity *= 0.94
        self.lifetime -= dt

    def draw(self, surface: pygame.Surface) -> None:
        if self.lifetime > 0:
            radius = max(1, round(self.radius * min(1.0, self.lifetime * 4)))
            pygame.draw.circle(
                surface,
                self.color,
                (round(self.position.x), round(self.position.y)),
                radius,
            )


@dataclass
class FloatingText:
    position: pygame.Vector2
    text: str
    lifetime: float = 0.75
    color: tuple[int, int, int] = (255, 222, 150)

    def update(self, dt: float) -> None:
        self.position.y -= 38 * dt
        self.lifetime -= dt

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        if self.lifetime > 0:
            label = cached_text(font, self.text, self.color)
            label.set_alpha(round(255 * min(1.0, self.lifetime * 3)))
            center = (round(self.position.x), round(self.position.y))
            surface.blit(label, label.get_rect(center=center))


class GameSession:
    def __init__(self) -> None:
        self.player = Player((WIDTH / 2, HEIGHT / 2))
        self.inventory = Inventory()
        self.inventory.add("pocket_blaster")
        self.inventory.add("bass_cannon")
        self.inventory.add("funk_jacket")
        self.inventory.add("dash_soles")
        self.inventory.add("medkit", 2)
        self.inventory.add("floor_snack", 2)
        self.inventory.equipped[ItemCategory.WEAPON] = 0
        self.inventory.apply_loadout(self.player)
        self.bullets: list[Bullet] = []
        self.targets = [
            Target(pygame.Vector2(260, 185)),
            Target(pygame.Vector2(700, 205)),
            Target(pygame.Vector2(690, 440)),
            Target(pygame.Vector2(285, 455)),
        ]
        self.enemies: list[Enemy] = []
        self.pickups: list[Pickup] = []
        self.wave = 1
        self.wave_pending = 0.0
        self.wave_banner_timer = 2.5
        self.spawn_wave()
        self.particles: list[Particle] = []
        self.floating_texts: list[FloatingText] = []
        self.score = 0
        self.high_score = 0
        self.combo = 1
        self.combo_timer = 0.0
        self.kills = 0
        self.beat_clock = BeatClock()

    def spawn_wave(self) -> None:
        is_boss_wave = self.wave % 5 == 0
        count = min(10, 2 + self.wave)
        self.enemies.clear()
        occupied: list[Enemy] = []
        if is_boss_wave:
            boss = Enemy(
                self._spawn_position(30, occupied),
                health=18 + min(self.wave, 18),
                speed=64,
                radius=30,
                kind="boss",
            )
            self.enemies.append(boss)
            occupied.append(boss)
        for _ in range(count):
            position = self._spawn_position(17, occupied)
            health = 3 + min(3, self.wave // 3)
            speed = 78 + min(55, self.wave * 4)
            enemy = Enemy(position, health=health, speed=speed)
            self.enemies.append(enemy)
            occupied.append(enemy)
        self.wave_banner_timer = 2.5

    def _spawn_position(self, radius: int, occupied: list[Enemy]) -> pygame.Vector2:
        spawn_areas = (
            (70, 230, 110, 560),
            (730, 890, 110, 560),
            (100, 860, 110, 170),
            (100, 860, 520, 590),
        )
        for _ in range(80):
            left, right, top, bottom = random.choice(spawn_areas)
            position = pygame.Vector2(
                random.randint(left, right),
                random.randint(top, bottom),
            )
            player_clear = position.distance_to(self.player.position) >= (
                radius + Player.RADIUS + 72
            )
            enemies_clear = all(
                position.distance_to(enemy.position) >= radius + enemy.radius + 12
                for enemy in occupied
            )
            if player_clear and enemies_clear:
                return position

        candidates = [
            pygame.Vector2(x, y)
            for x in (70, WIDTH - 70)
            for y in (110, HEIGHT - 50)
        ]
        return max(
            candidates,
            key=lambda point: min(
                [point.distance_to(self.player.position)]
                + [point.distance_to(enemy.position) for enemy in occupied]
            ),
        )

    def separate_enemies(self) -> None:
        for index, enemy in enumerate(self.enemies):
            if enemy.health <= 0:
                continue
            for other in self.enemies[index + 1 :]:
                if other.health <= 0:
                    continue
                offset = other.position - enemy.position
                minimum_distance = enemy.radius + other.radius + 2
                if offset.length_squared() >= minimum_distance**2:
                    continue
                if offset.length_squared() == 0:
                    offset.update(1, 0)
                else:
                    offset = offset.normalize()
                correction = (
                    minimum_distance - other.position.distance_to(enemy.position)
                ) / 2
                enemy.position -= offset * correction
                other.position += offset * correction
                enemy.position.x = max(
                    14 + enemy.radius,
                    min(WIDTH - 14 - enemy.radius, enemy.position.x),
                )
                enemy.position.y = max(
                    14 + enemy.radius,
                    min(HEIGHT - 14 - enemy.radius, enemy.position.y),
                )
                other.position.x = max(
                    14 + other.radius,
                    min(WIDTH - 14 - other.radius, other.position.x),
                )
                other.position.y = max(
                    14 + other.radius,
                    min(HEIGHT - 14 - other.radius, other.position.y),
                )

    def drop_pickup(self, enemy: Enemy) -> None:
        if enemy.kind == "boss" or random.random() < 0.25:
            item_id = random.choice(("medkit", "floor_snack"))
            self.pickups.append(Pickup(pygame.Vector2(enemy.position), item_id))

    def collect_pickups(self) -> int:
        remaining: list[Pickup] = []
        collected = 0
        for pickup in self.pickups:
            if (
                self.player.alive
                and self.player.position.distance_to(pickup.position)
                <= Player.RADIUS + 12
            ):
                if self.inventory.add(pickup.item_id):
                    collected += 1
                    continue
            remaining.append(pickup)
        self.pickups = remaining
        return collected

    def update_waves(self, dt: float) -> None:
        if self.wave_banner_timer > 0:
            self.wave_banner_timer = max(0.0, self.wave_banner_timer - dt)
        alive_enemies = [enemy for enemy in self.enemies if enemy.health > 0]
        if not alive_enemies:
            if self.wave_pending <= 0:
                self.wave_pending = 2.0
                bonus = 1000 * self.wave
                self.score += bonus
                self.floating_texts.append(
                    FloatingText(
                        pygame.Vector2(WIDTH // 2, 190),
                        f"WAVE CLEAR +{bonus}",
                        1.4,
                        (108, 225, 203),
                    )
                )
            else:
                self.wave_pending = max(0.0, self.wave_pending - dt)
                if self.wave_pending == 0:
                    self.wave += 1
                    self.spawn_wave()

    def register_hit(self, target: Target, damage: int) -> None:
        if self.combo_timer > 0:
            self.combo = min(9, self.combo + 1)
        else:
            self.combo = 1
        self.combo_timer = 1.8
        on_beat = self.beat_clock.on_beat
        hit_score = damage * 100 * self.combo
        if on_beat:
            hit_score += 100 * self.combo
        self.score += hit_score
        self.floating_texts.append(
            FloatingText(
                pygame.Vector2(target.position),
                f"+{hit_score}{' BEAT' if on_beat else ''}",
                color=(255, 211, 108),
            )
        )

        for _ in range(9):
            speed = random.uniform(55, 175)
            velocity = pygame.Vector2(
                random.uniform(-1, 1),
                random.uniform(-1, 1),
            )
            if velocity.length_squared() == 0:
                velocity = pygame.Vector2(1, 0)
            velocity.scale_to_length(speed)
            self.particles.append(
                Particle(
                    pygame.Vector2(target.position),
                    velocity,
                    random.uniform(0.25, 0.55),
                    random.choice(((255, 211, 108), (255, 129, 154), (108, 225, 203))),
                    random.uniform(2.5, 5.5),
                )
            )

    def register_destroyed(self, target: Target) -> None:
        bonus = 500 * self.combo
        self.score += bonus
        self.kills += 1
        self.floating_texts.append(
            FloatingText(
                pygame.Vector2(target.position),
                f"K.O. +{bonus}",
                1.1,
                (255, 142, 156),
            )
        )
