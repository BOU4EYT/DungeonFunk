import unittest
from unittest.mock import patch

import pygame

import main as game


class MainLoopTests(unittest.TestCase):
    def test_controls_back_button_returns_to_title(self) -> None:
        controls_button = game.button_rect(1, 3).center
        events = [
            [],
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": controls_button, "button": 1})],
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (480, 520), "button": 1})],
            [pygame.event.Event(pygame.QUIT)],
        ]
        with (
            patch.object(game.pygame.event, "get", side_effect=events),
            patch.object(game.SoundEffects, "optional", return_value=None),
            patch.object(game, "load_high_score", return_value=0),
            patch.object(game, "draw_menu", wraps=game.draw_menu) as draw_menu,
            patch.object(game.sys, "exit"),
            patch.object(game.pygame, "quit"),
        ):
            game.main()

        visited_modes = [call.args[3] for call in draw_menu.call_args_list]
        self.assertIn("controls", visited_modes)
        controls_index = visited_modes.index("controls")
        self.assertEqual(visited_modes[controls_index + 1], "title")

    def test_inventory_drop_requires_confirmation_and_can_be_cancelled(self) -> None:
        play_button = game.button_rect(0, 3).center
        events = [
            [],
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": play_button, "button": 1})],
            [pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_TAB, "unicode": "\t"})],
            [pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_x, "unicode": "x"})],
            [pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE, "unicode": ""})],
            [pygame.event.Event(pygame.QUIT)],
        ]
        with (
            patch.object(game.pygame.event, "get", side_effect=events),
            patch.object(game.SoundEffects, "optional", return_value=None),
            patch.object(game, "load_high_score", return_value=0),
            patch.object(game, "draw_inventory", wraps=game.draw_inventory) as draw_inventory,
            patch.object(
                game,
                "draw_drop_confirmation",
                wraps=game.draw_drop_confirmation,
            ) as draw_drop,
            patch.object(game.sys, "exit"),
            patch.object(game.pygame, "quit"),
        ):
            game.main()

        self.assertEqual(draw_drop.call_count, 1)
        inventory_sessions = [
            call.args[3] for call in draw_inventory.call_args_list
        ]
        self.assertTrue(inventory_sessions)
        self.assertIsNotNone(inventory_sessions[-1].inventory.selected)


if __name__ == "__main__":
    unittest.main()
