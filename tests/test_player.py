import unittest

import pygame

from player import Player


class PlayerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.player = Player((100, 100))
        self.bounds = pygame.Rect(0, 0, 300, 300)

    def test_diagonal_movement_is_not_faster(self) -> None:
        self.player.update(
            1 / 60,
            pygame.Vector2(1, 1),
            (200, 100),
            self.bounds,
        )
        diagonal_speed = self.player.velocity.length()
        cardinal_player = Player((100, 100))
        cardinal_player.update(
            1 / 60,
            pygame.Vector2(1, 0),
            (200, 100),
            self.bounds,
        )
        self.assertAlmostEqual(diagonal_speed, cardinal_player.velocity.length())

    def test_dash_uses_facing_when_no_movement_input(self) -> None:
        self.player.facing = pygame.Vector2(0, -1)
        self.assertTrue(self.player.try_dash(pygame.Vector2()))
        self.assertEqual(self.player.dash_direction, pygame.Vector2(0, -1))
        self.assertTrue(self.player.invulnerable)

    def test_dash_cannot_be_retriggered_until_cooldown_finishes(self) -> None:
        self.assertTrue(self.player.try_dash(pygame.Vector2(1, 0)))
        self.assertFalse(self.player.try_dash(pygame.Vector2(1, 0)))
        self.player.update(
            self.player.DASH_COOLDOWN,
            pygame.Vector2(),
            (200, 100),
            self.bounds,
        )
        self.assertTrue(self.player.dash_ready)

    def test_damage_respects_invulnerability_and_health_floor(self) -> None:
        self.assertTrue(self.player.take_damage())
        self.assertFalse(self.player.take_damage())
        self.assertEqual(self.player.health, self.player.MAX_HEALTH - 1)
        self.player.invulnerability_timer = 0
        self.assertTrue(self.player.take_damage(99))
        self.assertFalse(self.player.alive)
        self.assertEqual(self.player.health, 0)

    def test_shooting_obeys_fire_cooldown(self) -> None:
        bullet = self.player.try_shoot((200, 100))
        self.assertIsNotNone(bullet)
        self.assertAlmostEqual(bullet.velocity.length(), bullet.SPEED)
        self.assertIsNone(self.player.try_shoot((200, 100)))


if __name__ == "__main__":
    unittest.main()
