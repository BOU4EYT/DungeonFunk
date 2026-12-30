import unittest

import pygame

from inventory import Inventory, ItemCategory
from player import Player


class InventoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.inventory = Inventory()
        self.player = Player((100, 100))

    def test_consumables_stack_and_full_inventory_does_not_lose_items(self) -> None:
        inventory = Inventory(capacity=1)
        self.assertTrue(inventory.add("medkit", 3))
        self.assertFalse(inventory.add("medkit", 3))
        self.assertEqual(inventory.slots[0].quantity, 3)

    def test_equipping_weapon_changes_damage_and_fire_rate(self) -> None:
        self.inventory.add("bass_cannon")
        self.assertTrue(self.inventory.equip_selected(self.player))
        bullet = self.player.try_shoot((200, 100))
        self.assertEqual(bullet.damage, 2)
        self.assertAlmostEqual(self.player.fire_interval, 0.34)

    def test_equipping_and_dropping_gear_updates_player_stats(self) -> None:
        self.inventory.add("funk_jacket")
        self.assertTrue(self.inventory.equip_selected(self.player))
        self.assertEqual(self.player.max_health, Player.MAX_HEALTH + 2)
        self.assertTrue(self.inventory.drop_selected(self.player))
        self.assertEqual(self.player.max_health, Player.MAX_HEALTH)

        self.inventory.add("dash_soles")
        self.assertTrue(self.inventory.equip_selected(self.player))
        self.assertTrue(self.player.try_dash(pygame.Vector2(1, 0)))
        self.assertAlmostEqual(
            self.player.dash_cooldown,
            Player.DASH_COOLDOWN - 0.18,
        )

    def test_equipping_an_equipped_item_toggles_it_off(self) -> None:
        self.inventory.add("funk_jacket")
        self.assertTrue(self.inventory.equip_selected(self.player))
        self.assertTrue(self.inventory.equip_selected(self.player))
        self.assertFalse(self.inventory.is_equipped(0))
        self.assertEqual(self.player.max_health, Player.MAX_HEALTH)

    def test_medkit_heals_and_is_not_consumed_at_full_health(self) -> None:
        self.inventory.add("medkit", 2)
        self.assertFalse(self.inventory.use_selected(self.player))
        self.assertEqual(self.inventory.selected.quantity, 2)

        self.player.take_damage()
        self.assertTrue(self.inventory.use_selected(self.player))
        self.assertEqual(self.player.health, Player.MAX_HEALTH)
        self.assertEqual(self.inventory.selected.quantity, 1)

    def test_inventory_selection_rejects_out_of_range_slots(self) -> None:
        with self.assertRaises(IndexError):
            self.inventory.select(self.inventory.capacity)


if __name__ == "__main__":
    unittest.main()
