"""Inventory data and equipment effects for DungeonFunk."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from player import Player


class ItemCategory(Enum):
    WEAPON = "Weapon"
    GEAR = "Gear"
    CONSUMABLE = "Consumable"


@dataclass(frozen=True)
class ItemDefinition:
    item_id: str
    name: str
    category: ItemCategory
    description: str
    max_stack: int = 1
    damage: int = 1
    fire_interval: float = 0.19
    health_bonus: int = 0
    dash_cooldown_reduction: float = 0.0
    heal_amount: int = 0


@dataclass
class ItemStack:
    definition: ItemDefinition
    quantity: int = 1


ITEMS = {
    item.item_id: item
    for item in (
        ItemDefinition(
            "pocket_blaster",
            "Pocket Blaster",
            ItemCategory.WEAPON,
            "A dependable sidearm for clearing the first room.",
        ),
        ItemDefinition(
            "bass_cannon",
            "Bass Cannon",
            ItemCategory.WEAPON,
            "Heavy shots hit hard, but the beat is slower.",
            damage=2,
            fire_interval=0.34,
        ),
        ItemDefinition(
            "funk_jacket",
            "Funk Jacket",
            ItemCategory.GEAR,
            "Adds two hearts while equipped.",
            health_bonus=2,
        ),
        ItemDefinition(
            "dash_soles",
            "Dash Soles",
            ItemCategory.GEAR,
            "Shaves 0.18 seconds off the dash cooldown.",
            dash_cooldown_reduction=0.18,
        ),
        ItemDefinition(
            "medkit",
            "Medkit",
            ItemCategory.CONSUMABLE,
            "Restore two health. Cannot exceed max health.",
            max_stack=5,
            heal_amount=2,
        ),
        ItemDefinition(
            "floor_snack",
            "Floor Snack",
            ItemCategory.CONSUMABLE,
            "A questionable snack that restores one health.",
            max_stack=8,
            heal_amount=1,
        ),
    )
}


class Inventory:
    """Fixed-capacity grid with stackable consumables and equipment slots."""

    def __init__(self, capacity: int = 16) -> None:
        if capacity <= 0:
            raise ValueError("Inventory capacity must be positive.")
        self.slots: list[ItemStack | None] = [None] * capacity
        self.selected_index = 0
        self.equipped: dict[ItemCategory, int | None] = {
            ItemCategory.WEAPON: None,
            ItemCategory.GEAR: None,
        }

    @property
    def capacity(self) -> int:
        return len(self.slots)

    @property
    def selected(self) -> ItemStack | None:
        return self.slots[self.selected_index]

    def select(self, index: int) -> None:
        if not 0 <= index < self.capacity:
            raise IndexError("Inventory slot index is out of range.")
        self.selected_index = index

    def add(self, item_id: str, quantity: int = 1) -> bool:
        if item_id not in ITEMS:
            raise KeyError(f"Unknown item: {item_id}")
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")

        definition = ITEMS[item_id]
        compatible = [
            stack
            for stack in self.slots
            if stack is not None and stack.definition.item_id == item_id
        ]
        empty_count = sum(stack is None for stack in self.slots)
        capacity_left = sum(
            definition.max_stack - stack.quantity for stack in compatible
        ) + empty_count * definition.max_stack
        if quantity > capacity_left:
            return False

        remaining = quantity
        for stack in compatible:
            added = min(remaining, definition.max_stack - stack.quantity)
            stack.quantity += added
            remaining -= added
            if remaining == 0:
                return True

        for index, stack in enumerate(self.slots):
            if stack is None:
                added = min(remaining, definition.max_stack)
                self.slots[index] = ItemStack(definition, added)
                remaining -= added
                if remaining == 0:
                    return True
        return True

    def equip_selected(self, player: Player) -> bool:
        stack = self.selected
        if stack is None or stack.definition.category not in self.equipped:
            return False
        if self.equipped[stack.definition.category] == self.selected_index:
            return self.unequip_selected(player)
        self.equipped[stack.definition.category] = self.selected_index
        self.apply_loadout(player)
        return True

    def unequip_selected(self, player: Player) -> bool:
        stack = self.selected
        if stack is None or stack.definition.category not in self.equipped:
            return False
        if self.equipped[stack.definition.category] != self.selected_index:
            return False
        self.equipped[stack.definition.category] = None
        self.apply_loadout(player)
        return True

    def use_selected(self, player: Player) -> bool:
        stack = self.selected
        if (
            stack is None
            or stack.definition.category is not ItemCategory.CONSUMABLE
            or stack.definition.heal_amount <= 0
        ):
            return False
        if player.heal(stack.definition.heal_amount) == 0:
            return False
        stack.quantity -= 1
        if stack.quantity == 0:
            self.slots[self.selected_index] = None
        return True

    def drop_selected(self, player: Player) -> bool:
        stack = self.selected
        if stack is None:
            return False
        for category, index in self.equipped.items():
            if index == self.selected_index:
                self.equipped[category] = None
        self.slots[self.selected_index] = None
        self.apply_loadout(player)
        return True

    def apply_loadout(self, player: Player) -> None:
        weapon_stack = self._equipped_stack(ItemCategory.WEAPON)
        gear_stack = self._equipped_stack(ItemCategory.GEAR)
        weapon = weapon_stack.definition if weapon_stack else None
        gear = gear_stack.definition if gear_stack else None
        player.apply_loadout(
            weapon_damage=weapon.damage if weapon else 1,
            fire_interval=weapon.fire_interval if weapon else Player.FIRE_INTERVAL,
            health_bonus=gear.health_bonus if gear else 0,
            dash_cooldown_reduction=gear.dash_cooldown_reduction if gear else 0.0,
        )

    def is_equipped(self, index: int) -> bool:
        return index in self.equipped.values()

    def _equipped_stack(self, category: ItemCategory) -> ItemStack | None:
        index = self.equipped[category]
        if index is None:
            return None
        stack = self.slots[index]
        if stack is None or stack.definition.category is not category:
            return None
        return stack
