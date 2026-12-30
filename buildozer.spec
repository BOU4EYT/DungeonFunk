[app]

title = DungeonFunk
package.name = dungeonfunk
package.domain = org.dungeonfunk
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas
source.exclude_dirs = .git,.venv,.android-venv,.buildozer-toolchain,__pycache__,tests,bin,.buildozer
version = 0.1.0
requirements = python3,pygame==2.6.1
orientation = landscape
fullscreen = 1
android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.bootstrap = sdl2
p4a.branch = v2024.01.21
p4a.local_recipes = ./scripts/p4a_recipes

[buildozer]
log_level = 2
warn_on_root = 1
