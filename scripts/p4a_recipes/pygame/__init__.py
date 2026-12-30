import sh
from pythonforandroid.logger import shprint
from pythonforandroid.recipes.pygame import Pygame2Recipe


class DungeonFunkPygameRecipe(Pygame2Recipe):
    def build_arch(self, arch):
        shprint(
            sh.Command(self.hostpython_location),
            "-m",
            "pip",
            "install",
            "Cython==0.29.36",
        )
        super().build_arch(arch)


recipe = DungeonFunkPygameRecipe()
