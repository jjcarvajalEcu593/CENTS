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
        self.ctx.ensure_dir_exists(build_dir)
        # Descarga y extrae reportlab desde PyPI usando pip
        subprocess.check_call([
            sys.executable, "-m", "pip", "download",
            f"reportlab=={self.version}",
            "--no-deps",
            "-d", build_dir,
        ])
        subprocess.check_call([
            "sh", "-c",
            f"cd '{build_dir}' && (tar -xzf reportlab-*.tar.gz --strip-components=1 2>/dev/null || unzip -q -o reportlab-*.whl)"
        ])


recipe = ReportlabRecipe()
        ])


recipe = ReportlabRecipe()
