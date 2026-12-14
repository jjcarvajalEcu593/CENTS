"""CENTS - Sesión guardada localmente (user_data_dir en Android o ~/.cents/sesion.json en escritorio)."""
import json
import os


def _es_android():
    if "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ:
        return True
    try:
        from kivy.utils import platform
        return platform == "android"
    except Exception:
        return False


def _obtener_ruta_sesion():
    if _es_android():
        try:
            from kivy.app import App
            app = App.get_running_app()
            if app is not None and getattr(app, "user_data_dir", None):
                return os.path.join(app.user_data_dir, "sesion.json")
        except Exception:
            pass
        base = os.environ.get("ANDROID_PRIVATE") or os.path.expanduser("~")
        return os.path.join(base, "sesion.json")
    return os.path.join(os.path.expanduser("~"), ".cents", "sesion.json")


def guardar(token, usuario=None):
    try:
        ruta = _obtener_ruta_sesion()
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({"token": token, "usuario": usuario or {}}, f)
    except OSError:
        pass


def cargar():
    """Devuelve {'token':..., 'usuario':{...}} o None si no hay sesión guardada."""
    try:
        ruta = _obtener_ruta_sesion()
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if datos.get("token") else None
    except (OSError, ValueError):
        return None


def limpiar():
    try:
        os.remove(_obtener_ruta_sesion())
    except OSError:
        pass
