"""
CENTS - Configuración general de la aplicación Flask + SQLite.
"""

import os
from dataclasses import dataclass, field
from typing import Optional

DIRECTORIO_RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUTA_BD_DEFECTO = os.path.join(DIRECTORIO_RAIZ, "cents.db")

_ruta_auto_android: Optional[str] = None


def es_entorno_android() -> bool:
    """Detecta si el proceso corre dentro de Android (APK / python-for-android)."""
    if "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ:
        return True
    try:
        from kivy.utils import platform

        return platform == "android"
    except ImportError:
        return False


def _obtener_directorio_datos_android() -> str:
    """Devuelve el directorio escribible privado de la app en Android."""
    try:
        from kivy.app import App

        app_kivy = App.get_running_app()
        if app_kivy is not None and getattr(app_kivy, "user_data_dir", None):
            return app_kivy.user_data_dir
    except ImportError:
        pass

    for variable in ("ANDROID_PRIVATE", "HOME"):
        ruta = os.environ.get(variable)
        if ruta:
            return ruta

    return os.path.expanduser("~")


def resolver_puerto() -> int:
    """Devuelve el puerto configurado en `CENTS_PORT` o `0` (puerto dinámico en modo embebido)."""
    valor = os.environ.get("CENTS_PORT", "").strip()
    if not valor:
        return 0
    try:
        puerto = int(valor)
        return puerto if 0 <= puerto <= 65535 else 0
    except ValueError:
        return 0


def resolver_ruta_bd() -> str:
    """
    Resuelve la ruta de SQLite:
    - Respeta `CENTS_DB_PATH` si fue definida externamente.
    - En Android, asigna `CENTS_DB_PATH` a `<user_data_dir>/cents.db` (directorio escribible).
    - En Windows/Linux, mantiene `cents.db` en la raíz del backend.
    """
    global _ruta_auto_android

    ruta_env = os.environ.get("CENTS_DB_PATH")
    if ruta_env and ruta_env != _ruta_auto_android:
        return ruta_env

    if es_entorno_android():
        directorio_datos = _obtener_directorio_datos_android()
        os.makedirs(directorio_datos, exist_ok=True)
        ruta_android = os.path.join(directorio_datos, "cents.db")
        _ruta_auto_android = ruta_android
        os.environ["CENTS_DB_PATH"] = ruta_android
        return ruta_android

    return RUTA_BD_DEFECTO


@dataclass(frozen=True)
class ConfiguracionApp:
    titulo: str = "CENTS API"
    descripcion: str = "API del sistema financiero personal CENTS (Flask + SQLite)"
    version: str = "2.0.0"
    prefijo_api: str = "/api"
    ruta_bd: str = field(default_factory=resolver_ruta_bd)
    secreto_tokens: str = os.environ.get(
        "CENTS_SECRET_KEY",
        "cents-clave-local-desarrollo-cambiar-en-produccion",
    )
    duracion_token_segundos: int = 60 * 60 * 24  # 24 horas
    permitir_modo_demo_sin_token: bool = True
    host: str = "127.0.0.1"
    puerto: int = field(default_factory=resolver_puerto)


config = ConfiguracionApp()
