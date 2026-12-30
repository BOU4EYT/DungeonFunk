"""Launch the DungeonFunk player-combat prototype."""

from __future__ import annotations

import os
import random
import sys
from dataclasses import dataclass

import pygame

from inventory import Inventory, ItemCategory
from mobile_controls import MobileControls
from player import Bullet, Player


WIDTH = 960
HEIGHT = 640
FPS = 120
BACKGROUND = (21, 26, 39)
GRID = (31, 39, 55)
TEXT = (229, 236, 245)
MUTED = (151, 165, 184)
ACCENT = (108, 225, 203)


@dataclass
class Target:
    position: pygame.Vector2
    health: int = 3
    radius: int = 20
    respawn_timer: float = 0.0
    hit_flash: float = 0.0

    def update(self, dt: float) -> None:
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.health <= 0:
            self.respawn_timer -= dt
            if self.respawn_timer <= 0:
                self.health = 3

    def hit(self, damage: int) -> None:
        if self.health > 0:
            self.health = max(0, self.health - damage)
            self.hit_flash = 0.08
            if self.health == 0:
                self.respawn_timer = 1.2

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
            if self.attack_cooldown <= 0:
                if player.take_damage():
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
            label = font.render(self.text, True, self.color)
            label.set_alpha(round(255 * min(1.0, self.lifetime * 3)))
            center = (round(self.position.x), round(self.position.y))
            surface.blit(label, label.get_rect(center=center))


def draw_arena(surface: pygame.Surface) -> None:
    surface.fill(BACKGROUND)
    for x in range(0, WIDTH, 48):
        pygame.draw.line(surface, GRID, (x, 0), (x, HEIGHT), 1)
    for y in range(0, HEIGHT, 48):
        pygame.draw.line(surface, GRID, (0, y), (WIDTH, y), 1)
    pygame.draw.rect(surface, (62, 75, 96), (12, 12, WIDTH - 24, HEIGHT - 24), 2)


def draw_hud(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    player: Player,
    targets: list[Target],
    session: "GameSession | None" = None,
) -> None:
    panel = pygame.Surface((WIDTH, 78), pygame.SRCALPHA)
    panel.fill((13, 17, 28, 230))
    surface.blit(panel, (0, 0))

    label = font.render("DUNGEONFUNK", True, ACCENT)
    surface.blit(label, (24, 15))

    for index in range(player.max_health):
        color = (255, 106, 130) if index < player.health else (76, 57, 72)
        pygame.draw.rect(surface, color, (24 + index * 24, 47, 17, 12), border_radius=3)
    hp_label_x = 24 + player.max_health * 24 + 5
    surface.blit(small_font.render("HP", True, MUTED), (hp_label_x, 45))

    dash_text = "DASH READY" if player.dash_ready else f"DASH {player.dash_cooldown:.1f}s"
    dash_color = ACCENT if player.dash_ready else MUTED
    surface.blit(small_font.render(dash_text, True, dash_color), (hp_label_x + 43, 45))

    alive_targets = sum(target.health > 0 for target in targets)
    surface.blit(
        small_font.render(f"TRAINING DUMMIES  {alive_targets}/{len(targets)}", True, TEXT),
        (WIDTH - 272, 45),
    )

    if session is not None:
        score_text = small_font.render(f"SCORE {session.score:06d}", True, TEXT)
        surface.blit(score_text, (WIDTH - score_text.get_width() - 24, 15))
        if session.combo > 1:
            combo_color = (255, 211, 108) if session.combo_timer > 0.6 else MUTED
            combo = font.render(f"x{session.combo} COMBO", True, combo_color)
            surface.blit(combo, combo.get_rect(topright=(WIDTH - 24, 38)))
        alive_enemies = sum(enemy.health > 0 for enemy in session.enemies)
        wave_text = small_font.render(
            f"WAVE {session.wave}   ENEMIES {alive_enemies}",
            True,
            TEXT,
        )
        surface.blit(wave_text, wave_text.get_rect(midtop=(WIDTH // 2, 15)))

    help_text = "WASD move   MOUSE aim   HOLD LMB fire   SHIFT dash"
    surface.blit(small_font.render(help_text, True, MUTED), (24, HEIGHT - 31))

    if not player.alive:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 10, 18, 185))
        surface.blit(overlay, (0, 0))
        message = font.render("OUT OF JUICE", True, (255, 142, 156))
        prompt = small_font.render("Press R to get back in the groove", True, TEXT)
        surface.blit(message, message.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 12)))
        surface.blit(prompt, prompt.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 22)))


def movement_input(keys: pygame.key.ScancodeWrapper) -> pygame.Vector2:
    return pygame.Vector2(
        float(keys[pygame.K_d] or keys[pygame.K_RIGHT])
        - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
        float(keys[pygame.K_s] or keys[pygame.K_DOWN])
        - float(keys[pygame.K_w] or keys[pygame.K_UP]),
    )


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
        self.wave = 1
        self.wave_pending = 0.0
        self.wave_banner_timer = 2.5
        self.spawn_wave()
        self.particles: list[Particle] = []
        self.floating_texts: list[FloatingText] = []
        self.score = 0
        self.combo = 1
        self.combo_timer = 0.0
        self.kills = 0

    def spawn_wave(self) -> None:
        is_boss_wave = self.wave % 5 == 0
        count = 2 + self.wave
        self.enemies.clear()
        if is_boss_wave:
            position = pygame.Vector2(WIDTH - 150, HEIGHT // 2)
            self.enemies.append(
                Enemy(
                    position,
                    health=18 + self.wave,
                    speed=64,
                    radius=30,
                    kind="boss",
                )
            )
        for index in range(count):
            side = index % 4
            if side == 0:
                position = pygame.Vector2(random.randint(70, 230), random.randint(110, 560))
            elif side == 1:
                position = pygame.Vector2(random.randint(730, 890), random.randint(110, 560))
            elif side == 2:
                position = pygame.Vector2(random.randint(100, 860), random.randint(110, 170))
            else:
                position = pygame.Vector2(random.randint(100, 860), random.randint(520, 590))
            health = 3 + min(3, self.wave // 3)
            speed = 78 + min(55, self.wave * 4)
            self.enemies.append(Enemy(position, health=health, speed=speed))
        self.wave_banner_timer = 2.5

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
        hit_score = damage * 100 * self.combo
        self.score += hit_score
        self.floating_texts.append(
            FloatingText(
                pygame.Vector2(target.position),
                f"+{hit_score}",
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


def button_rect(index: int, total: int) -> pygame.Rect:
    return pygame.Rect(WIDTH // 2 - 132, HEIGHT // 2 - total * 29 + index * 58, 264, 44)


def enter_dev_code(buffer: str, digit: str) -> tuple[str, bool]:
    if not digit.isdigit():
        return buffer, False
    buffer = (buffer + digit)[-4:]
    if buffer == "1525":
        return "", True
    return buffer, False


def draw_menu(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    screen_mode: str,
    selected: int,
    dev_unlocked: bool,
    code_buffer: str,
) -> list[pygame.Rect]:
    draw_arena(surface)
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((9, 12, 21, 210))
    surface.blit(shade, (0, 0))

    if screen_mode == "controls":
        title = font.render("CONTROLS", True, ACCENT)
        surface.blit(title, title.get_rect(center=(WIDTH // 2, 150)))
        lines = (
            "WASD / arrows  -  Move",
            "Mouse  -  Aim",
            "Hold left mouse  -  Fire",
            "Shift  -  Dash",
            "Tab  -  Inventory",
            "Esc  -  Pause / return",
            "Touch: left side move, right side aim + fire",
        )
        for index, line in enumerate(lines):
            rendered = small_font.render(line, True, TEXT)
            surface.blit(rendered, rendered.get_rect(center=(WIDTH // 2, 220 + index * 32)))
        back_button = pygame.Rect(WIDTH // 2 - 132, 500, 264, 44)
        pygame.draw.rect(surface, (30, 39, 55), back_button, border_radius=8)
        pygame.draw.rect(surface, ACCENT, back_button, 2, border_radius=8)
        back_text = small_font.render("Back", True, TEXT)
        surface.blit(back_text, back_text.get_rect(center=back_button.center))
        hint = small_font.render("Press Esc or Enter to return", True, MUTED)
        surface.blit(hint, hint.get_rect(center=(WIDTH // 2, 565)))
        return [back_button]

    if screen_mode == "title":
        title = pygame.font.Font(None, 76).render("DUNGEONFUNK", True, ACCENT)
        subtitle = small_font.render("A roguelike rhythm in the dark", True, MUTED)
        surface.blit(title, title.get_rect(center=(WIDTH // 2, 140)))
        surface.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 190)))
        options = ["Play", "Controls"]
        if dev_unlocked:
            options.append("Dev Room")
        options.append("Quit")
    else:
        title = font.render("PAUSED", True, ACCENT)
        surface.blit(title, title.get_rect(center=(WIDTH // 2, 190)))
        options = ["Resume", "Inventory", "Main Menu", "Quit"]

    rects: list[pygame.Rect] = []
    for index, label in enumerate(options):
        rect = button_rect(index, len(options))
        rects.append(rect)
        active = index == selected
        fill = (44, 71, 82) if active else (30, 39, 55)
        border = ACCENT if active else (69, 84, 105)
        pygame.draw.rect(surface, fill, rect, border_radius=8)
        pygame.draw.rect(surface, border, rect, 2, border_radius=8)
        text = small_font.render(label, True, TEXT)
        surface.blit(text, text.get_rect(center=rect.center))

    if screen_mode == "title":
        code_text = (
            "DEV TOOLS UNLOCKED  -  1525"
            if dev_unlocked
            else f"Type 1525 here to unlock dev tools  [{code_buffer or '____'}]"
        )
        code_surface = small_font.render(code_text, True, ACCENT if dev_unlocked else MUTED)
        surface.blit(code_surface, code_surface.get_rect(center=(WIDTH // 2, 510)))
    else:
        hint = small_font.render("Up/Down select   Enter confirm   Esc resume", True, MUTED)
        surface.blit(hint, hint.get_rect(center=(WIDTH // 2, 530)))
    return rects


def draw_inventory(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    session: GameSession,
    mobile: bool = False,
) -> list[pygame.Rect]:
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((9, 12, 21, 225))
    surface.blit(shade, (0, 0))
    title = font.render("INVENTORY", True, ACCENT)
    surface.blit(title, (36, 28))
    subtitle = small_font.render("16-slot field kit", True, MUTED)
    surface.blit(subtitle, (37, 61))

    cell_width, cell_height, gap = 96, 86, 10
    origin_x, origin_y = 38, 128
    cell_rects: list[pygame.Rect] = []
    for index, stack in enumerate(session.inventory.slots):
        column, row = index % 4, index // 4
        rect = pygame.Rect(
            origin_x + column * (cell_width + gap),
            origin_y + row * (cell_height + gap),
            cell_width,
            cell_height,
        )
        cell_rects.append(rect)
        selected = index == session.inventory.selected_index
        fill = (44, 68, 78) if selected else (29, 38, 53)
        border = ACCENT if selected else (68, 80, 99)
        pygame.draw.rect(surface, fill, rect, border_radius=7)
        pygame.draw.rect(surface, border, rect, 2 if selected else 1, border_radius=7)
        if stack is None:
            continue
        category = stack.definition.category
        color = {
            ItemCategory.WEAPON: (255, 205, 121),
            ItemCategory.GEAR: (119, 190, 255),
            ItemCategory.CONSUMABLE: (255, 129, 154),
        }[category]
        pygame.draw.circle(surface, color, (rect.x + 19, rect.y + 20), 8)
        name = small_font.render(stack.definition.name[:12], True, TEXT)
        surface.blit(name, (rect.x + 10, rect.y + 40))
        if stack.quantity > 1:
            count = small_font.render(f"x{stack.quantity}", True, TEXT)
            surface.blit(count, (rect.right - count.get_width() - 7, rect.y + 5))
        if session.inventory.is_equipped(index):
            badge = small_font.render("EQUIPPED", True, ACCENT)
            surface.blit(badge, (rect.x + 10, rect.bottom - 20))

    panel = pygame.Rect(472, 128, 450, 374)
    pygame.draw.rect(surface, (23, 31, 45), panel, border_radius=9)
    pygame.draw.rect(surface, (68, 80, 99), panel, 1, border_radius=9)
    stack = session.inventory.selected
    if stack is None:
        empty_text = font.render("Empty slot", True, MUTED)
        surface.blit(empty_text, (panel.x + 22, panel.y + 24))
        detail_lines = ["Choose an item from the grid."]
    else:
        heading = font.render(stack.definition.name, True, TEXT)
        category = small_font.render(stack.definition.category.value.upper(), True, ACCENT)
        surface.blit(heading, (panel.x + 22, panel.y + 20))
        surface.blit(category, (panel.x + 22, panel.y + 57))
        detail_lines = [stack.definition.description]
        if stack.definition.category is ItemCategory.WEAPON:
            detail_lines.append(f"Damage: {stack.definition.damage}")
            detail_lines.append(f"Shot interval: {stack.definition.fire_interval:.2f}s")
        elif stack.definition.category is ItemCategory.GEAR:
            if stack.definition.health_bonus:
                detail_lines.append(f"Max health: +{stack.definition.health_bonus}")
            if stack.definition.dash_cooldown_reduction:
                detail_lines.append(
                    f"Dash cooldown: -{stack.definition.dash_cooldown_reduction:.2f}s"
                )
        else:
            detail_lines.append(f"Stack: {stack.quantity}")
        if session.inventory.is_equipped(session.inventory.selected_index):
            detail_lines.append("Currently equipped")

    line_y = panel.y + 102
    for line in detail_lines:
        wrapped = [line[start : start + 43] for start in range(0, len(line), 43)] or [""]
        for part in wrapped:
            rendered = small_font.render(part, True, MUTED)
            surface.blit(rendered, (panel.x + 22, line_y))
            line_y += 25

    equipped = session.inventory.equipped
    weapon_index = equipped[ItemCategory.WEAPON]
    weapon = session.inventory.slots[weapon_index] if weapon_index is not None else None
    gear_index = equipped[ItemCategory.GEAR]
    gear = session.inventory.slots[gear_index] if gear_index is not None else None
    loadout = small_font.render(
        f"Weapon: {weapon.definition.name if weapon else 'None'}",
        True,
        TEXT,
    )
    surface.blit(loadout, (panel.x + 22, panel.bottom - 65))
    gear_text = small_font.render(
        f"Gear: {gear.definition.name if gear else 'None'}",
        True,
        TEXT,
    )
    surface.blit(gear_text, (panel.x + 22, panel.bottom - 37))

    if mobile:
        for action, rect in inventory_action_rects().items():
            pygame.draw.rect(surface, (30, 43, 58), rect, border_radius=7)
            pygame.draw.rect(surface, (108, 225, 203), rect, 2, border_radius=7)
            text = small_font.render(action.upper(), True, TEXT)
            surface.blit(text, text.get_rect(center=rect.center))
    else:
        hints = small_font.render(
            "Arrows select   Enter equip   Space use   X drop   Tab/Esc back",
            True,
            MUTED,
        )
        surface.blit(hints, (38, HEIGHT - 31))
    return cell_rects


def inventory_action_rects() -> dict[str, pygame.Rect]:
    button_width = 142
    gap = 10
    start_x = (WIDTH - (4 * button_width + 3 * gap)) // 2
    return {
        action: pygame.Rect(start_x + index * (button_width + gap), HEIGHT - 74, button_width, 42)
        for index, action in enumerate(("equip", "use", "drop", "back"))
    }


def draw_dev_tools(
    surface: pygame.Surface, small_font: pygame.font.Font, message: str
) -> None:
    panel = pygame.Surface((264, 124), pygame.SRCALPHA)
    panel.fill((11, 17, 26, 220))
    surface.blit(panel, (WIDTH - 280, 88))
    lines = (
        "DEV ROOM  [F1 hides tools]",
        "1 weapon   2 gear   3 medkit   5 enemy",
        "4 spawn target at cursor",
        "H heal   Tab inventory",
        message,
    )
    for index, line in enumerate(lines):
        color = ACCENT if index == 0 else MUTED
        surface.blit(small_font.render(line, True, color), (WIDTH - 270, 96 + index * 21))


def main() -> None:
    pygame.init()
    pygame.display.set_caption("DungeonFunk")
    mobile = sys.platform == "android" or "ANDROID_ARGUMENT" in os.environ
    display_flags = pygame.FULLSCREEN if mobile else 0
    screen = pygame.display.set_mode((WIDTH, HEIGHT), display_flags)
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 30)
    small_font = pygame.font.Font(None, 22)
    arena = pygame.Rect(14, 14, WIDTH - 28, HEIGHT - 28)
    session = GameSession()
    screen_mode = "title"
    pause_return = "playing"
    inventory_return = "playing"
    menu_selection = 0
    dev_unlocked = False
    code_buffer = ""
    dev_tools_visible = True
    dev_message = "Ready."
    dev_message_timer = 0.0
    buttons: list[pygame.Rect] = []
    inventory_rects: list[pygame.Rect] = []
    touch_controls = MobileControls()
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.MOUSEBUTTONDOWN and getattr(event, "touch", False):
                continue
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and screen_mode == "title":
                if event.unicode.isdigit():
                    code_buffer, unlocked = enter_dev_code(code_buffer, event.unicode)
                    if unlocked:
                        dev_unlocked = True
                        menu_selection = 0
                elif event.key in (pygame.K_UP, pygame.K_w):
                    menu_selection = (menu_selection - 1) % (3 + int(dev_unlocked))
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    menu_selection = (menu_selection + 1) % (3 + int(dev_unlocked))
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if menu_selection == 0:
                        session = GameSession()
                        screen_mode = "playing"
                    elif menu_selection == 1:
                        screen_mode = "controls"
                    elif dev_unlocked and menu_selection == 2:
                        session = GameSession()
                        screen_mode = "devroom"
                    else:
                        running = False
            elif event.type == pygame.KEYDOWN and screen_mode == "controls":
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    screen_mode = "title"
            elif event.type == pygame.MOUSEBUTTONDOWN and screen_mode in (
                "title",
                "pause",
            ):
                for index, rect in enumerate(buttons):
                    if rect.collidepoint(event.pos):
                        menu_selection = index
                        if screen_mode == "title":
                            if index == 0:
                                session = GameSession()
                                screen_mode = "playing"
                            elif index == 1:
                                screen_mode = "controls"
                            elif dev_unlocked and index == 2:
                                session = GameSession()
                                screen_mode = "devroom"
                            else:
                                running = False
                        else:
                            if index == 0:
                                screen_mode = pause_return
                            elif index == 1:
                                inventory_return = "pause"
                                screen_mode = "inventory"
                            elif index == 2:
                                screen_mode = "title"
                                menu_selection = 0
                            else:
                                running = False
                        break
            elif event.type == pygame.MOUSEBUTTONDOWN and screen_mode == "controls":
                if buttons and buttons[0].collidepoint(event.pos):
                    screen_mode = "title"
            elif event.type == pygame.KEYDOWN and screen_mode == "pause":
                options_count = 4
                if event.key in (pygame.K_UP, pygame.K_w):
                    menu_selection = (menu_selection - 1) % options_count
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    menu_selection = (menu_selection + 1) % options_count
                elif event.key == pygame.K_ESCAPE:
                    screen_mode = pause_return
                elif event.key == pygame.K_TAB:
                    inventory_return = "pause"
                    screen_mode = "inventory"
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if menu_selection == 0:
                        screen_mode = pause_return
                    elif menu_selection == 1:
                        inventory_return = "pause"
                        screen_mode = "inventory"
                    elif menu_selection == 2:
                        screen_mode = "title"
                        menu_selection = 0
                    else:
                        running = False
            elif event.type == pygame.KEYDOWN and screen_mode == "inventory":
                index = session.inventory.selected_index
                if event.key in (pygame.K_ESCAPE, pygame.K_TAB):
                    screen_mode = inventory_return
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    session.inventory.select(max(0, index - 1))
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    session.inventory.select(min(session.inventory.capacity - 1, index + 1))
                elif event.key in (pygame.K_UP, pygame.K_w):
                    session.inventory.select(max(0, index - 4))
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    session.inventory.select(min(session.inventory.capacity - 1, index + 4))
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    session.inventory.equip_selected(session.player)
                elif event.key == pygame.K_SPACE:
                    session.inventory.use_selected(session.player)
                elif event.key == pygame.K_x:
                    session.inventory.drop_selected(session.player)
            elif event.type == pygame.MOUSEBUTTONDOWN and screen_mode == "inventory":
                for action, rect in inventory_action_rects().items():
                    if rect.collidepoint(event.pos):
                        if action == "equip":
                            session.inventory.equip_selected(session.player)
                        elif action == "use":
                            session.inventory.use_selected(session.player)
                        elif action == "drop":
                            session.inventory.drop_selected(session.player)
                        else:
                            screen_mode = inventory_return
                        break
                for index, rect in enumerate(inventory_rects):
                    if rect.collidepoint(event.pos):
                        session.inventory.select(index)
                        if event.button == 3:
                            if not session.inventory.equip_selected(session.player):
                                session.inventory.use_selected(session.player)
                        break
            elif event.type == pygame.FINGERDOWN:
                point = (round(event.x * WIDTH), round(event.y * HEIGHT))
                if screen_mode in ("playing", "devroom"):
                    action = touch_controls.finger_down(event.finger_id, point)
                    if action == "dash":
                        direction = movement_input(pygame.key.get_pressed())
                        session.player.try_dash(direction + touch_controls.movement())
                    elif action == "inventory":
                        inventory_return = screen_mode
                        screen_mode = "inventory"
                    elif action == "pause":
                        pause_return = screen_mode
                        screen_mode = "pause"
                        menu_selection = 0
                else:
                    pygame.event.post(
                        pygame.event.Event(
                            pygame.MOUSEBUTTONDOWN,
                            {"pos": point, "button": 1},
                        )
                    )
            elif event.type == pygame.FINGERMOTION:
                point = (round(event.x * WIDTH), round(event.y * HEIGHT))
                touch_controls.finger_motion(event.finger_id, point)
            elif event.type == pygame.FINGERUP:
                touch_controls.finger_up(event.finger_id)
            elif event.type == pygame.KEYDOWN and screen_mode in ("playing", "devroom"):
                if event.key == pygame.K_ESCAPE:
                    pause_return = screen_mode
                    screen_mode = "pause"
                    menu_selection = 0
                elif event.key == pygame.K_TAB:
                    inventory_return = screen_mode
                    screen_mode = "inventory"
                elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                    direction = movement_input(pygame.key.get_pressed())
                    session.player.try_dash(direction + touch_controls.movement())
                elif event.key == pygame.K_r and not session.player.alive:
                    session = GameSession()
                elif screen_mode == "devroom":
                    if event.key == pygame.K_F1:
                        dev_tools_visible = not dev_tools_visible
                    elif event.key == pygame.K_h:
                        session.player.heal(session.player.max_health)
                        dev_message = "Health restored."
                        dev_message_timer = 2.0
                    elif event.key == pygame.K_1:
                        added = session.inventory.add("bass_cannon")
                        dev_message = "Bass Cannon added." if added else "Inventory is full."
                        dev_message_timer = 2.0
                    elif event.key == pygame.K_2:
                        added = session.inventory.add("funk_jacket")
                        dev_message = "Funk Jacket added." if added else "Inventory is full."
                        dev_message_timer = 2.0
                    elif event.key == pygame.K_3:
                        added = session.inventory.add("medkit")
                        dev_message = "Medkit added." if added else "Inventory is full."
                        dev_message_timer = 2.0
                    elif event.key == pygame.K_4:
                        x, y = pygame.mouse.get_pos()
                        x = max(arena.left + 24, min(arena.right - 24, x))
                        y = max(arena.top + 88, min(arena.bottom - 24, y))
                        session.targets.append(Target(pygame.Vector2(x, y)))
                        dev_message = "Target spawned."
                        dev_message_timer = 2.0
                    elif event.key == pygame.K_5:
                        x, y = pygame.mouse.get_pos()
                        x = max(arena.left + 24, min(arena.right - 24, x))
                        y = max(arena.top + 88, min(arena.bottom - 24, y))
                        session.enemies.append(
                            Enemy(pygame.Vector2(x, y), health=3, speed=90)
                        )
                        dev_message = "Enemy spawned."
                        dev_message_timer = 2.0

        keys = pygame.key.get_pressed()
        if screen_mode in ("playing", "devroom"):
            move_direction = movement_input(keys) + touch_controls.movement()
            aim_position = touch_controls.aim_position() or pygame.mouse.get_pos()
            session.player.update(
                dt, move_direction, aim_position, arena
            )
            session.combo_timer = max(0.0, session.combo_timer - dt)
            if session.combo_timer == 0:
                session.combo = 1
            for particle in session.particles:
                particle.update(dt)
            session.particles = [particle for particle in session.particles if particle.lifetime > 0]
            for floating_text in session.floating_texts:
                floating_text.update(dt)
            session.floating_texts = [
                text for text in session.floating_texts if text.lifetime > 0
            ]
            session.update_waves(dt)
            if (
                pygame.mouse.get_pressed()[0] or touch_controls.firing
            ) and session.player.alive:
                bullet = session.player.try_shoot(aim_position)
                if bullet is not None:
                    session.bullets.append(bullet)
            for bullet in session.bullets:
                bullet.update(dt)
                for enemy in session.enemies:
                    if (
                        enemy.health > 0
                        and bullet.alive
                        and bullet.position.distance_to(enemy.position)
                        <= enemy.radius + bullet.RADIUS
                    ):
                        was_alive = enemy.health > 0
                        enemy.hit(bullet.damage)
                        session.register_hit(enemy, bullet.damage)
                        if was_alive and enemy.health == 0:
                            session.register_destroyed(enemy)
                        bullet.lifetime = 0
                for target in session.targets:
                    if (
                        target.health > 0
                        and bullet.alive
                        and bullet.position.distance_to(target.position)
                        <= target.radius + bullet.RADIUS
                    ):
                        was_alive = target.health > 0
                        target.hit(bullet.damage)
                        session.register_hit(target, bullet.damage)
                        if was_alive and target.health == 0:
                            session.register_destroyed(target)
                        bullet.lifetime = 0
            session.bullets = [
                bullet
                for bullet in session.bullets
                if bullet.alive
                and arena.collidepoint(round(bullet.position.x), round(bullet.position.y))
            ]
            for target in session.targets:
                target.update(dt)
            for enemy in session.enemies:
                enemy.update(dt, session.player, arena)

        draw_arena(screen)
        if session.wave_banner_timer > 0:
            banner = font.render(f"WAVE {session.wave}", True, ACCENT)
            banner.set_alpha(round(255 * min(1.0, session.wave_banner_timer * 2)))
            screen.blit(banner, banner.get_rect(center=(WIDTH // 2, 112)))
        for target in session.targets:
            target.draw(screen)
        for enemy in session.enemies:
            enemy.draw(screen)
        for bullet in session.bullets:
            bullet.draw(screen)
        for particle in session.particles:
            particle.draw(screen)
        for floating_text in session.floating_texts:
            floating_text.draw(screen, small_font)
        session.player.draw(screen)
        draw_hud(screen, font, small_font, session.player, session.targets, session)
        if screen_mode == "title":
            buttons = draw_menu(
                screen, font, small_font, screen_mode, menu_selection, dev_unlocked, code_buffer
            )
        elif screen_mode == "controls":
            draw_menu(screen, font, small_font, screen_mode, 0, dev_unlocked, code_buffer)
        elif screen_mode == "pause":
            buttons = draw_menu(
                screen, font, small_font, screen_mode, menu_selection, dev_unlocked, code_buffer
            )
        elif screen_mode == "inventory":
            inventory_rects = draw_inventory(
                screen, font, small_font, session, mobile=mobile
            )
        elif screen_mode == "devroom":
            if dev_message_timer > 0:
                dev_message_timer = max(0.0, dev_message_timer - dt)
            if dev_tools_visible:
                draw_dev_tools(screen, small_font, dev_message if dev_message_timer else "Ready.")
        if mobile and screen_mode in ("playing", "devroom"):
            touch_controls.draw(screen, small_font)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
