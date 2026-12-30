import unittest

import pygame

from inventory import Inventory
from main import (
    HEIGHT,
    WIDTH,
    GameSession,
    Enemy,
    Pickup,
    Target,
    dev_code_button,
    dev_heal_message,
    draw_inventory,
    draw_menu,
    enter_dev_code,
    inventory_action_at,
    inventory_action_rects,
    is_primary_click,
    mouse_should_fire,
    wrap_text,
)
from high_score import BeatClock, load_high_score, save_high_score
from player import Player
import tempfile
from pathlib import Path
from rendering import cached_overlay, cached_text


class MenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.font.init()
        cls.font = pygame.font.Font(None, 30)
        cls.small_font = pygame.font.Font(None, 22)

    def setUp(self) -> None:
        self.surface = pygame.Surface((WIDTH, HEIGHT))

    def test_title_code_unlocks_only_on_exact_sequence(self) -> None:
        buffer = ""
        unlocked = False
        for digit in "1525":
            buffer, unlocked = enter_dev_code(buffer, digit)
        self.assertTrue(unlocked)
        self.assertEqual(buffer, "")

        buffer = ""
        for digit in "1524":
            buffer, unlocked = enter_dev_code(buffer, digit)
        self.assertFalse(unlocked)

    def test_numeric_dev_room_keypad_accepts_the_unlock_sequence(self) -> None:
        buffer = ""
        unlocked = False
        for index in (0, 4, 1, 4):
            buffer, unlocked, _ = dev_code_button(buffer, index)
        self.assertTrue(unlocked)
        self.assertEqual(buffer, "")

    def test_title_menu_hides_dev_room_until_unlocked(self) -> None:
        locked_buttons = draw_menu(
            self.surface,
            self.font,
            self.small_font,
            "title",
            0,
            False,
            "",
        )
        unlocked_buttons = draw_menu(
            self.surface,
            self.font,
            self.small_font,
            "title",
            0,
            True,
            "",
        )
        self.assertEqual(len(locked_buttons), 3)
        self.assertEqual(len(unlocked_buttons), 4)

    def test_controls_screen_has_a_touchable_back_button(self) -> None:
        buttons = draw_menu(
            self.surface,
            self.font,
            self.small_font,
            "controls",
            0,
            False,
            "",
        )

        self.assertEqual(len(buttons), 1)
        self.assertTrue(buttons[0].collidepoint(WIDTH // 2, 520))

    def test_primary_click_detection_ignores_scroll_wheel_buttons(self) -> None:
        self.assertTrue(is_primary_click(1))
        self.assertFalse(is_primary_click(4))
        self.assertFalse(is_primary_click(5))

    def test_mobile_inventory_actions_are_not_active_on_desktop(self) -> None:
        drop_center = inventory_action_rects()["drop"].center
        self.assertIsNone(inventory_action_at(drop_center, mobile=False))
        self.assertEqual(inventory_action_at(drop_center, mobile=True), "drop")

    def test_touch_movement_does_not_trigger_mouse_fire_on_android(self) -> None:
        self.assertFalse(mouse_should_fire(True, (True, False, False)))
        self.assertTrue(mouse_should_fire(False, (True, False, False)))

    def test_dead_dev_player_is_not_reported_as_healed(self) -> None:
        player = Player((100, 100))
        player.health = 0
        self.assertEqual(dev_heal_message(player), "No health restored.")
        self.assertEqual(player.health, 0)

    def test_inventory_text_wraps_without_splitting_words(self) -> None:
        lines = wrap_text("Pocket Blaster", self.small_font, 76)
        self.assertEqual(lines, ["Pocket", "Blaster"])

    def test_static_overlay_surfaces_are_cached(self) -> None:
        first = cached_overlay((16, 16), (0, 0, 0, 100))
        second = cached_overlay((16, 16), (0, 0, 0, 100))
        self.assertIs(first, second)

    def test_rendered_text_surfaces_are_cached(self) -> None:
        first = cached_text(self.small_font, "cached", (255, 255, 255))
        second = cached_text(self.small_font, "cached", (255, 255, 255))
        self.assertIs(first, second)

    def test_inventory_screen_draws_full_grid(self) -> None:
        session = GameSession()
        rects = draw_inventory(self.surface, self.font, self.small_font, session)
        self.assertEqual(len(rects), 16)

    def test_hits_build_score_combo_and_effects(self) -> None:
        session = GameSession()
        target = session.targets[0]

        session.register_hit(target, 1)
        first_score = session.score
        session.register_hit(target, 1)

        self.assertGreater(session.score, first_score)
        self.assertGreater(session.combo, 1)
        self.assertTrue(session.particles)
        self.assertTrue(session.floating_texts)

    def test_enemy_chases_player_and_wave_spawns(self) -> None:
        session = GameSession()
        player = session.player
        enemy = Enemy(pygame.Vector2(40, 40), health=3, speed=100)
        enemy.update(
            0.1,
            player,
            pygame.Rect(14, 14, WIDTH - 28, HEIGHT - 28),
        )

        self.assertGreater(enemy.position.distance_to(pygame.Vector2(40, 40)), 0)
        self.assertGreater(len(session.enemies), 0)
        self.assertEqual(session.wave, 1)

    def test_every_fifth_wave_spawns_a_boss(self) -> None:
        session = GameSession()
        session.wave = 5
        session.spawn_wave()

        bosses = [enemy for enemy in session.enemies if enemy.kind == "boss"]
        self.assertEqual(len(bosses), 1)
        self.assertGreaterEqual(bosses[0].health, 20)

    def test_destroyed_training_dummies_do_not_respawn(self) -> None:
        target = Target(pygame.Vector2(100, 100))
        target.hit(99)
        target.update(20)
        self.assertEqual(target.health, 0)

    def test_wave_spawns_avoid_player_and_each_other_and_cap_enemy_count(self) -> None:
        session = GameSession()
        session.wave = 40
        session.spawn_wave()

        self.assertLessEqual(len(session.enemies), 11)
        for enemy in session.enemies:
            self.assertGreaterEqual(
                enemy.position.distance_to(session.player.position),
                enemy.radius + Player.RADIUS + 70,
            )
        for index, enemy in enumerate(session.enemies):
            for other in session.enemies[index + 1 :]:
                self.assertGreaterEqual(
                    enemy.position.distance_to(other.position),
                    enemy.radius + other.radius + 11,
                )
        self.assertTrue(all(enemy.health <= 6 for enemy in session.enemies if enemy.kind != "boss"))
        bosses = [enemy for enemy in session.enemies if enemy.kind == "boss"]
        self.assertTrue(not bosses or bosses[0].health <= 36)

    def test_enemy_separation_pushes_overlapping_enemies_apart(self) -> None:
        session = GameSession()
        first = Enemy(pygame.Vector2(400, 300))
        second = Enemy(pygame.Vector2(400, 300))
        session.enemies = [first, second]

        session.separate_enemies()

        self.assertAlmostEqual(
            first.position.distance_to(second.position),
            first.radius + second.radius + 2,
        )

    def test_pickups_restore_inventory_and_remain_when_inventory_is_full(self) -> None:
        session = GameSession()
        session.inventory = Inventory(capacity=1)
        session.inventory.add("pocket_blaster")
        session.pickups = [Pickup(pygame.Vector2(session.player.position), "medkit")]

        self.assertEqual(session.collect_pickups(), 0)
        self.assertEqual(len(session.pickups), 1)

        session.inventory.drop_selected(session.player)
        self.assertEqual(session.collect_pickups(), 1)
        self.assertFalse(session.pickups)
        self.assertEqual(session.inventory.selected.definition.item_id, "medkit")

    def test_on_beat_hits_score_a_bonus(self) -> None:
        on_beat = GameSession()
        off_beat = GameSession()
        on_beat.beat_clock.elapsed = 0.5
        off_beat.beat_clock.elapsed = 0.25

        on_beat.register_hit(on_beat.targets[0], 1)
        off_beat.register_hit(off_beat.targets[0], 1)

        self.assertEqual(on_beat.score - off_beat.score, 100)

    def test_beat_clock_advances_at_a_steady_interval(self) -> None:
        clock = BeatClock()
        self.assertTrue(clock.update(0.01))
        self.assertFalse(clock.update(0.1))
        self.assertTrue(clock.update(0.4))

    def test_high_score_persists_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "nested" / "high_score.json")
            self.assertEqual(load_high_score(path), 0)
            save_high_score(12345, path)
            self.assertEqual(load_high_score(path), 12345)


if __name__ == "__main__":
    unittest.main()
