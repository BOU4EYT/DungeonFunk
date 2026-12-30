from pythonforandroid.recipes.pygame import Pygame2Recipe


class DungeonFunkPygameRecipe(Pygame2Recipe):
    depends = Pygame2Recipe.depends + ["cython"]


recipe = DungeonFunkPygameRecipe()
