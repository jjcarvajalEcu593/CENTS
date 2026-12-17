import os
import subprocess
import sys
from pythonforandroid.recipe import PythonRecipe


class ReportlabRecipe(PythonRecipe):
    name = "reportlab"
    version = "4.2.5"
    url = None
    depends = ["python3", "pillow"]
    call_hostpython_via_targetpython = False
    install_in_hostpython = False

    def unpack(self, arch):
        build_dir = self.get_build_dir(arch)
        os.makedirs(build_dir, exist_ok=True)
        # Fuerza la descarga del código fuente (.tar.gz) desde PyPI, no el .whl
        subprocess.check_call([
            sys.executable, "-m", "pip", "download",
            f"reportlab=={self.version}",
            "--no-deps",
            "--no-binary=:all:",
            "-d", build_dir,
        ])
        subprocess.check_call([
            "sh", "-c",
            f"cd '{build_dir}' && tar -xzf reportlab-*.tar.gz --strip-components=1"
        ])


recipe = ReportlabRecipe()
