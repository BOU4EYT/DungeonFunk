import unittest

import pygame

from mobile_controls import DASH_BUTTON, INVENTORY_BUTTON, PAUSE_BUTTON, MobileControls


class MobileControlsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.controls = MobileControls()

    def test_left_touch_moves_with_a_clamped_virtual_joystick(self) -> None:
        self.controls.finger_down(1, (100, 520))
        self.controls.finger_motion(1, (300, 520))

        self.assertAlmostEqual(self.controls.movement().x, 1)
        self.assertAlmostEqual(self.controls.movement().y, 0)

        self.controls.finger_up(1)
        self.assertEqual(self.controls.movement(), pygame.Vector2())

    def test_right_touch_aims_and_fires_independently(self) -> None:
        self.controls.finger_down(1, (100, 520))
        self.controls.finger_motion(1, (120, 520))
        self.controls.finger_down(2, (800, 300))
        self.controls.finger_motion(2, (850, 260))

        self.assertTrue(self.controls.firing)
        self.assertEqual(self.controls.aim_position(), (850, 260))

        self.controls.finger_up(2)
        self.assertFalse(self.controls.firing)
        self.assertIsNone(self.controls.aim_position())
        self.assertNotEqual(self.controls.movement(), pygame.Vector2())

    def test_action_buttons_are_reported_without_claiming_a_stick(self) -> None:
        self.assertEqual(
            self.controls.finger_down(1, DASH_BUTTON.center),
            "dash",
        )
        self.assertEqual(
            self.controls.finger_down(2, INVENTORY_BUTTON.center),
            "inventory",
        )
        self.assertEqual(
            self.controls.finger_down(3, PAUSE_BUTTON.center),
            "pause",
        )
        self.assertEqual(self.controls.movement(), pygame.Vector2())


if __name__ == "__main__":
    unittest.main()
