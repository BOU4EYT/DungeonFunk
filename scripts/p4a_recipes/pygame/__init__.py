from pythonforandroid.recipes.pygame import Pygame2Recipe


class DungeonFunkPygameRecipe(Pygame2Recipe):
    hostpython_prerequisites = Pygame2Recipe.hostpython_prerequisites + [
        "Cython==0.29.36"
    ]


recipe = DungeonFunkPygameRecipe()
