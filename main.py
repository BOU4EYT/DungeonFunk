"""Launch the DungeonFunk player-combat prototype."""

from __future__ import annotations

import os
import sys

import pygame

from audio import SoundEffects
from high_score import load_high_score, save_high_score
from game_config import ACCENT, BACKGROUND, FPS, GRID, HEIGHT, MUTED, TEXT, WIDTH
from game_state import Enemy, FloatingText, GameSession, Particle, Pickup, Target
from inventory import ItemCategory
from mobile_controls import MobileControls, touch_position
from player import Player
from rendering import cached_font, cached_overlay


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
    mobile: bool = False,
) -> None:
    panel = cached_overlay((WIDTH, 78), (13, 17, 28, 230))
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
        beat_rect = pygame.Rect(WIDTH // 2 - 60, 53, 120, 8)
        pygame.draw.rect(surface, (49, 60, 78), beat_rect, border_radius=4)
        marker_x = beat_rect.left + round(beat_rect.width * session.beat_clock.phase)
        pygame.draw.circle(surface, (255, 211, 108), (marker_x, beat_rect.centery), 6)

    help_text = (
        "Tap RESTART to retry"
        if mobile and not player.alive
        else "Touch controls shown on screen"
        if mobile
        else "WASD move   MOUSE aim   HOLD LMB fire   SHIFT dash"
    )
    surface.blit(small_font.render(help_text, True, MUTED), (24, HEIGHT - 31))

    if not player.alive:
        overlay = cached_overlay((WIDTH, HEIGHT), (8, 10, 18, 185))
        surface.blit(overlay, (0, 0))
        message = font.render("OUT OF JUICE", True, (255, 142, 156))
        prompt = small_font.render(
            "Tap the button or press R to restart" if mobile else "Press R to get back in the groove",
            True,
            TEXT,
        )
        surface.blit(message, message.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 12)))
        surface.blit(prompt, prompt.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 22)))


def movement_input(keys: pygame.key.ScancodeWrapper) -> pygame.Vector2:
    return pygame.Vector2(
        float(keys[pygame.K_d] or keys[pygame.K_RIGHT])
        - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
        float(keys[pygame.K_s] or keys[pygame.K_DOWN])
        - float(keys[pygame.K_w] or keys[pygame.K_UP]),
    )


def is_primary_click(button: int) -> bool:
    return button == 1


def inventory_action_at(
    position: tuple[int, int],
    *,
    mobile: bool,
) -> str | None:
    if not mobile:
        return None
    return next(
        (
            action
            for action, rect in inventory_action_rects().items()
            if rect.collidepoint(position)
        ),
        None,
    )


def mouse_should_fire(mobile: bool, mouse_buttons: tuple[bool, ...]) -> bool:
    return not mobile and bool(mouse_buttons[0])


def dev_heal_message(player: Player) -> str:
    healed = player.heal(player.max_health)
    return "Health restored." if healed else "No health restored."


def button_rect(index: int, total: int) -> pygame.Rect:
    return pygame.Rect(WIDTH // 2 - 132, HEIGHT // 2 - total * 29 + index * 58, 264, 44)


def enter_dev_code(buffer: str, digit: str) -> tuple[str, bool]:
    if not digit.isdigit():
        return buffer, False
    buffer = (buffer + digit)[-4:]
    if buffer == "1525":
        return "", True
    return buffer, False


def dev_code_button(
    buffer: str,
    index: int,
) -> tuple[str, bool, bool]:
    if 0 <= index <= 8:
        buffer, unlocked = enter_dev_code(buffer, str(index + 1))
        return buffer, unlocked, unlocked
    if index == 9:
        return buffer, False, True
    if index == 10:
        buffer, unlocked = enter_dev_code(buffer, "0")
        return buffer, unlocked, unlocked
    if index == 11:
        return "", False, False
    if index == 12:
        return buffer, buffer == "1525", True
    raise IndexError("Dev code button index is out of range.")


def draw_menu(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    screen_mode: str,
    selected: int,
    dev_unlocked: bool,
    code_buffer: str,
    high_score: int = 0,
) -> list[pygame.Rect]:
    draw_arena(surface)
    shade = cached_overlay((WIDTH, HEIGHT), (9, 12, 21, 210))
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
            "R  -  Restart after being knocked out",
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

    if screen_mode == "devcode":
        title = font.render("DEV ROOM CODE", True, ACCENT)
        surface.blit(title, title.get_rect(center=(WIDTH // 2, 180)))
        code = small_font.render(code_buffer or "____", True, TEXT)
        surface.blit(code, code.get_rect(center=(WIDTH // 2, 225)))
        rects: list[pygame.Rect] = []
        labels = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "BACK", "0", "CLEAR")
        for index, label in enumerate(labels):
            column, row = index % 3, index // 3
            rect = pygame.Rect(WIDTH // 2 - 132 + column * 92, 264 + row * 64, 80, 52)
            rects.append(rect)
            pygame.draw.rect(surface, (30, 39, 55), rect, border_radius=8)
            pygame.draw.rect(surface, ACCENT, rect, 2, border_radius=8)
            text = small_font.render(label, True, TEXT)
            surface.blit(text, text.get_rect(center=rect.center))
        done = pygame.Rect(WIDTH // 2 - 132, 525, 264, 44)
        rects.append(done)
        pygame.draw.rect(surface, (44, 71, 82), done, border_radius=8)
        pygame.draw.rect(surface, ACCENT, done, 2, border_radius=8)
        done_text = small_font.render("DONE", True, TEXT)
        surface.blit(done_text, done_text.get_rect(center=done.center))
        return rects

    if screen_mode == "title":
        title = cached_font(76).render("DUNGEONFUNK", True, ACCENT)
        subtitle = small_font.render("Hit on the beat for bonus points", True, MUTED)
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
            else f"Tap or type 1525 to unlock dev tools  [{code_buffer or '____'}]"
        )
        code_surface = small_font.render(code_text, True, ACCENT if dev_unlocked else MUTED)
        surface.blit(code_surface, code_surface.get_rect(center=(WIDTH // 2, 510)))
        best = small_font.render(f"BEST SCORE  {high_score:06d}", True, MUTED)
        surface.blit(best, best.get_rect(center=(WIDTH // 2, 550)))
    else:
        hint = small_font.render("Up/Down select   Enter confirm   Esc resume", True, MUTED)
        surface.blit(hint, hint.get_rect(center=(WIDTH // 2, 530)))
    return rects


def dev_code_rect() -> pygame.Rect:
    return pygame.Rect(300, 486, 360, 48)


def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and font.size(candidate)[0] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def draw_inventory(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    session: GameSession,
    mobile: bool = False,
) -> list[pygame.Rect]:
    shade = cached_overlay((WIDTH, HEIGHT), (9, 12, 21, 225))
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
        for line_index, line in enumerate(
            wrap_text(stack.definition.name, small_font, cell_width - 14)[:2]
        ):
            name = small_font.render(line, True, TEXT)
            surface.blit(name, (rect.x + 7, rect.y + 37 + line_index * 20))
        if stack.quantity > 1:
            count = small_font.render(f"x{stack.quantity}", True, TEXT)
            surface.blit(count, (rect.right - count.get_width() - 7, rect.y + 5))
        if session.inventory.is_equipped(index):
            badge = small_font.render("EQ", True, ACCENT)
            surface.blit(badge, (rect.right - badge.get_width() - 6, rect.bottom - 19))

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
        for part in wrap_text(line, small_font, panel.width - 44):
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
            label = "UNEQUIP" if action == "equip" and session.inventory.is_equipped(
                session.inventory.selected_index
            ) else action.upper()
            text = small_font.render(label, True, TEXT)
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


def drop_confirmation_rects() -> dict[str, pygame.Rect]:
    return {
        "confirm": pygame.Rect(WIDTH // 2 - 160, HEIGHT // 2 + 38, 140, 44),
        "cancel": pygame.Rect(WIDTH // 2 + 20, HEIGHT // 2 + 38, 140, 44),
    }


def draw_drop_confirmation(
    surface: pygame.Surface,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    item_name: str,
) -> None:
    shade = cached_overlay((WIDTH, HEIGHT), (5, 8, 15, 200))
    surface.blit(shade, (0, 0))
    panel = pygame.Rect(WIDTH // 2 - 220, HEIGHT // 2 - 80, 440, 180)
    pygame.draw.rect(surface, (23, 31, 45), panel, border_radius=10)
    pygame.draw.rect(surface, ACCENT, panel, 2, border_radius=10)
    title = font.render(f"Drop {item_name}?", True, TEXT)
    surface.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 34)))
    for label, rect in drop_confirmation_rects().items():
        pygame.draw.rect(surface, (35, 48, 65), rect, border_radius=8)
        pygame.draw.rect(surface, ACCENT, rect, 2, border_radius=8)
        rendered = small_font.render(label.upper(), True, TEXT)
        surface.blit(rendered, rendered.get_rect(center=rect.center))


def draw_dev_tools(
    surface: pygame.Surface, small_font: pygame.font.Font, message: str
) -> None:
    panel = cached_overlay((264, 124), (11, 17, 26, 220))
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


def create_session(high_score: int = 0) -> GameSession:
    session = GameSession()
    session.high_score = high_score
    return session


def persist_score(score: int, high_score: int) -> int:
    if score > high_score:
        save_high_score(score)
        return score
    return high_score


def main() -> None:
    pygame.init()
    pygame.display.set_caption("DungeonFunk")
    sounds = SoundEffects.optional()
    high_score = load_high_score()
    mobile = sys.platform == "android" or "ANDROID_ARGUMENT" in os.environ
    display_flags = pygame.FULLSCREEN | pygame.SCALED if mobile else 0
    screen = pygame.display.set_mode((WIDTH, HEIGHT), display_flags)
    clock = pygame.time.Clock()
    font = cached_font(30)
    small_font = cached_font(22)
    arena = pygame.Rect(14, 14, WIDTH - 28, HEIGHT - 28)
    session = create_session(high_score)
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
    drop_confirmation = False
    back_keys = {pygame.K_ESCAPE, getattr(pygame, "K_AC_BACK", pygame.K_ESCAPE)}
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if (
                mobile
                and screen_mode in ("playing", "devroom")
                and event.type == pygame.MOUSEBUTTONDOWN
                and getattr(event, "touch", False)
            ):
                continue
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and screen_mode == "title":
                if event.key in back_keys:
                    running = False
                elif event.unicode.isdigit():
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
                        high_score = persist_score(session.score, high_score)
                        session = create_session(high_score)
                        screen_mode = "playing"
                    elif menu_selection == 1:
                        screen_mode = "controls"
                    elif dev_unlocked and menu_selection == 2:
                        high_score = persist_score(session.score, high_score)
                        session = create_session(high_score)
                        screen_mode = "devroom"
                    else:
                        running = False
            elif event.type == pygame.KEYDOWN and screen_mode == "devcode":
                if event.key in back_keys:
                    screen_mode = "title"
                elif event.unicode.isdigit():
                    code_buffer, unlocked = enter_dev_code(code_buffer, event.unicode)
                    if unlocked:
                        dev_unlocked = True
                        screen_mode = "title"
                elif event.key == pygame.K_BACKSPACE:
                    code_buffer = code_buffer[:-1]
            elif event.type == pygame.KEYDOWN and screen_mode == "controls":
                if event.key in back_keys or event.key == pygame.K_RETURN:
                    screen_mode = "title"
            elif event.type == pygame.MOUSEBUTTONDOWN and screen_mode in (
                "title",
                "pause",
            ):
                if not is_primary_click(event.button):
                    continue
                if (
                    screen_mode == "title"
                    and not dev_unlocked
                    and dev_code_rect().collidepoint(event.pos)
                ):
                    screen_mode = "devcode"
                    continue
                for index, rect in enumerate(buttons):
                    if rect.collidepoint(event.pos):
                        menu_selection = index
                        if screen_mode == "title":
                            if index == 0:
                                high_score = persist_score(session.score, high_score)
                                session = create_session(high_score)
                                screen_mode = "playing"
                            elif index == 1:
                                screen_mode = "controls"
                            elif dev_unlocked and index == 2:
                                high_score = persist_score(session.score, high_score)
                                session = create_session(high_score)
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
                                high_score = persist_score(session.score, high_score)
                                screen_mode = "title"
                                menu_selection = 0
                            else:
                                running = False
                        break
            elif event.type == pygame.MOUSEBUTTONDOWN and screen_mode == "controls":
                if is_primary_click(event.button) and buttons and buttons[0].collidepoint(event.pos):
                    screen_mode = "title"
            elif event.type == pygame.MOUSEBUTTONDOWN and screen_mode == "devcode":
                if not is_primary_click(event.button):
                    continue
                for index, rect in enumerate(buttons):
                    if not rect.collidepoint(event.pos):
                        continue
                    code_buffer, unlocked, close = dev_code_button(code_buffer, index)
                    if unlocked:
                        dev_unlocked = True
                    if close:
                        screen_mode = "title"
                    break
            elif event.type == pygame.KEYDOWN and screen_mode == "pause":
                options_count = 4
                if event.key in (pygame.K_UP, pygame.K_w):
                    menu_selection = (menu_selection - 1) % options_count
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    menu_selection = (menu_selection + 1) % options_count
                elif event.key in back_keys:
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
                        high_score = persist_score(session.score, high_score)
                        screen_mode = "title"
                        menu_selection = 0
                    else:
                        running = False
            elif event.type == pygame.KEYDOWN and screen_mode == "inventory":
                index = session.inventory.selected_index
                if event.key in back_keys or event.key == pygame.K_TAB:
                    if drop_confirmation:
                        drop_confirmation = False
                    else:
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
                    if drop_confirmation:
                        session.inventory.drop_selected(session.player)
                        drop_confirmation = False
                    elif session.inventory.selected is not None:
                        drop_confirmation = True
                elif event.key == pygame.K_u:
                    session.inventory.unequip_selected(session.player)
            elif event.type == pygame.MOUSEBUTTONDOWN and screen_mode == "inventory":
                if drop_confirmation:
                    if event.button == 1:
                        rects = drop_confirmation_rects()
                        if rects["confirm"].collidepoint(event.pos):
                            session.inventory.drop_selected(session.player)
                            drop_confirmation = False
                        elif rects["cancel"].collidepoint(event.pos):
                            drop_confirmation = False
                    continue
                action = (
                    inventory_action_at(event.pos, mobile=mobile)
                    if is_primary_click(event.button)
                    else None
                )
                if action == "equip":
                    session.inventory.equip_selected(session.player)
                elif action == "use":
                    session.inventory.use_selected(session.player)
                elif action == "drop":
                    drop_confirmation = session.inventory.selected is not None
                elif action == "back":
                    screen_mode = inventory_return
                if event.button in (1, 3):
                    for index, rect in enumerate(inventory_rects):
                        if rect.collidepoint(event.pos):
                            session.inventory.select(index)
                            if event.button == 3:
                                if not session.inventory.equip_selected(session.player):
                                    session.inventory.use_selected(session.player)
                            break
            elif event.type == pygame.FINGERDOWN:
                point = touch_position(
                    (event.x, event.y),
                    pygame.display.get_window_size(),
                    screen.get_size(),
                )
                if screen_mode in ("playing", "devroom"):
                    action = touch_controls.finger_down(
                        event.finger_id,
                        point,
                        game_over=not session.player.alive,
                    )
                    if action == "dash":
                        direction = movement_input(pygame.key.get_pressed())
                        session.player.try_dash(direction + touch_controls.movement())
                    elif action == "restart":
                        high_score = persist_score(session.score, high_score)
                        session = create_session(high_score)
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
                point = touch_position(
                    (event.x, event.y),
                    pygame.display.get_window_size(),
                    screen.get_size(),
                )
                touch_controls.finger_motion(event.finger_id, point)
            elif event.type == pygame.FINGERUP:
                touch_controls.finger_up(event.finger_id)
            elif event.type == pygame.KEYDOWN and screen_mode in ("playing", "devroom"):
                if event.key in back_keys:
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
                    high_score = persist_score(session.score, high_score)
                    session = create_session(high_score)
                elif screen_mode == "devroom":
                    if event.key == pygame.K_F1:
                        dev_tools_visible = not dev_tools_visible
                    elif event.key == pygame.K_h:
                        dev_message = dev_heal_message(session.player)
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
            if session.beat_clock.update(dt) and sounds is not None:
                sounds.play_beat()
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
            mouse_firing = mouse_should_fire(mobile, pygame.mouse.get_pressed())
            if (mouse_firing or touch_controls.firing) and session.player.alive:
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
                        if sounds is not None:
                            sounds.play_hit()
                        if was_alive and enemy.health == 0:
                            session.register_destroyed(enemy)
                            session.drop_pickup(enemy)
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
                        if sounds is not None:
                            sounds.play_hit()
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
            session.separate_enemies()
            if session.collect_pickups() and sounds is not None:
                sounds.play_pickup()

            session.high_score = max(session.high_score, session.score)
            if not session.player.alive:
                high_score = persist_score(session.score, high_score)

        draw_arena(screen)
        if session.wave_banner_timer > 0:
            banner = font.render(f"WAVE {session.wave}", True, ACCENT)
            banner.set_alpha(round(255 * min(1.0, session.wave_banner_timer * 2)))
            screen.blit(banner, banner.get_rect(center=(WIDTH // 2, 112)))
        for target in session.targets:
            target.draw(screen)
        for enemy in session.enemies:
            enemy.draw(screen)
        for pickup in session.pickups:
            pickup.draw(screen, small_font)
        for bullet in session.bullets:
            bullet.draw(screen)
        for particle in session.particles:
            particle.draw(screen)
        for floating_text in session.floating_texts:
            floating_text.draw(screen, small_font)
        session.player.draw(screen)
        draw_hud(
            screen,
            font,
            small_font,
            session.player,
            session.targets,
            session,
            mobile=mobile,
        )
        if screen_mode == "title":
            buttons = draw_menu(
                screen,
                font,
                small_font,
                screen_mode,
                menu_selection,
                dev_unlocked,
                code_buffer,
                high_score,
            )
        elif screen_mode == "controls":
            buttons = draw_menu(
                screen, font, small_font, screen_mode, 0, dev_unlocked, code_buffer, high_score
            )
        elif screen_mode == "devcode":
            buttons = draw_menu(
                screen, font, small_font, screen_mode, 0, dev_unlocked, code_buffer, high_score
            )
        elif screen_mode == "pause":
            buttons = draw_menu(
                screen,
                font,
                small_font,
                screen_mode,
                menu_selection,
                dev_unlocked,
                code_buffer,
                high_score,
            )
        elif screen_mode == "inventory":
            inventory_rects = draw_inventory(
                screen, font, small_font, session, mobile=mobile
            )
            selected_stack = session.inventory.selected
            if drop_confirmation and selected_stack is not None:
                item_name = selected_stack.definition.name
                if selected_stack.quantity > 1:
                    item_name += f" x{selected_stack.quantity}"
                draw_drop_confirmation(screen, font, small_font, item_name)
        elif screen_mode == "devroom":
            if dev_message_timer > 0:
                dev_message_timer = max(0.0, dev_message_timer - dt)
            if dev_tools_visible:
                draw_dev_tools(screen, small_font, dev_message if dev_message_timer else "Ready.")
        if mobile and screen_mode in ("playing", "devroom"):
            touch_controls.draw(
                screen,
                small_font,
                game_over=not session.player.alive,
            )
        pygame.display.flip()

    persist_score(session.score, high_score)
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
