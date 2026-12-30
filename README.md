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
- **Touch (Android)**: drag the left control to move, drag on the right half to
  aim and fire, and use the on-screen Dash, Bag, and Pause buttons. Tap Restart
  after a defeat; Android system Back pauses or returns to the previous screen.
- **Tab**: open the paused 4x4 inventory
- **Esc**: pause, or return to the previous screen
- **R**: restart after health reaches zero

The inventory contains weapons, gear, and stackable healing items. Select a
slot with the arrow keys, press **Enter** to equip or unequip, **Space** to use
a consumable, **U** to unequip, or press **X** twice to confirm dropping an
item. Healing pickups can drop from enemies and are collected by walking over
them; a pickup stays in the arena while the inventory is full.

Hits build a combo multiplier, add score, and trigger punchy hit particles
and floating score feedback. Land hits on the moving beat for bonus points.
Procedural beat, hit, and pickup sounds play when audio is available. The best
score is saved locally between runs.

Enemies now stalk the arena and deal contact damage; clear each wave to earn
a bonus and face a faster, tougher next wave.

Every fifth wave is a boss encounter: a high-health Funk Beast joins the rush.

Enter **1525** on the title screen (or tap the code prompt to open the touch
keypad) to unlock the dev room. There, **1** spawns a
weapon, **2** spawns gear, **3** spawns a medkit, **4** spawns a target at the
mouse, **H** restores health, and **F1** toggles the tool hint panel.

Run the tests with `python -m unittest discover -s tests`.

## Android testing

Install Python 3.11, Buildozer and its Android prerequisites once, then build a
debug APK:

```bash
sudo apt-get install -y autoconf automake build-essential ccache cmake git \
  libffi-dev libltdl-dev libncurses-dev libssl-dev libtinfo6 libtool \
  openjdk-17-jdk pkg-config zlib1g-dev
python3.11 -m pip install --user --break-system-packages \
  buildozer==1.5.0 cmake==3.31.6 Cython==0.29.36
export PATH="$HOME/.local/bin:$PATH"
./scripts/build-apk.sh
```

The first build downloads and configures the Android SDK/NDK and takes longer;
subsequent local builds reuse `.buildozer/`. The APK is written to `bin/`.
The APK supports Android 7.0 (API 24) and newer.
The **Android APK** GitHub Actions workflow also builds on pushes affecting the
game/build configuration and supports manual runs; its APK is available as a
workflow artifact.
