from pythonforandroid.recipe import PythonRecipe


class ReportlabRecipe(PythonRecipe):
    name = "reportlab"
    version = "4.2.5"
    url = None
    depends = ["python3", "pillow"]
    call_hostpython_via_targetpython = False
    install_in_hostpython = False


recipe = ReportlabRecipe()
