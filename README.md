# DungeonFunk

A playable top-down shooter prototype with placeholder character art and a
first-pass inventory/menu flow. The shapes can be replaced with pixel-art
sprites later.

## Run

```bash
python -m pip install -r requirements.txt
python main.py
```

## Controls

- **WASD** or **arrow keys**: move
- **Mouse**: aim
- **Hold left mouse button**: fire
- **Left Shift**: dash in the movement direction, or toward the aim direction
  when standing still. The dash briefly prevents damage and has a short cooldown.
- **Tab**: open the paused 4x4 inventory
- **Esc**: pause, or return to the previous screen
- **R**: restart after health reaches zero

The inventory contains weapons, gear, and stackable healing items. Select a
slot with the arrow keys, press **Enter** to equip, **Space** to use a
consumable, or **X** to drop it. Training dummies are target practice.

Hits build a combo multiplier, add score, and trigger punchy hit particles
and floating score feedback.

Enemies now stalk the arena and deal contact damage; clear each wave to earn
a bonus and face a faster, tougher next wave.

Every fifth wave is a boss encounter: a high-health Funk Beast joins the rush.

Enter **1525** on the title screen to unlock the dev room. There, **1** spawns a
weapon, **2** spawns gear, **3** spawns a medkit, **4** spawns a target at the
mouse, **H** restores health, and **F1** toggles the tool hint panel.

Run the tests with `python -m unittest discover -s tests`.
