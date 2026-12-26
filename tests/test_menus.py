import unittest

import pygame

from main import (
    HEIGHT,
    WIDTH,
    GameSession,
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

    def test_inventory_screen_draws_full_grid(self) -> None:
        session = GameSession()
        rects = draw_inventory(self.surface, self.font, self.small_font, session)
        self.assertEqual(len(rects), 16)


if __name__ == "__main__":
    unittest.main()
