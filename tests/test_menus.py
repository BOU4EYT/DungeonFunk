import unittest

import pygame

from main import (
    HEIGHT,
    WIDTH,
    GameSession,
    Enemy,
    draw_inventory,
    draw_menu,
    enter_dev_code,
)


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


if __name__ == "__main__":
    unittest.main()
