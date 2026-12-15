"""
CENTS - Punto de entrada unificado (Desktop y Android / Buildozer).

1. Instancia la app Kivy (`AplicacionCents`) para resolver `user_data_dir` en Android.
2. Configura `CENTS_DB_PATH` en una ruta escribible antes de inicializar Flask + SQLite.
3. Inicia el servidor Flask embebido en `127.0.0.1` con puerto dinámico (`0`),
   expone la URL real en `CENTS_API_URL` y ejecuta la interfaz Kivy.
"""

import os
import sys
import threading

RAIZ_PROYECTO = os.path.dirname(os.path.abspath(__file__))
RUTA_FRONTEND = os.path.join(RAIZ_PROYECTO, "CENTS_FrontEnd")
RUTA_BACKEND = os.path.join(RAIZ_PROYECTO, "CENTS_BackEnd")

for ruta in (RUTA_FRONTEND, RUTA_BACKEND):
    if os.path.isdir(ruta) and ruta not in sys.path:
        sys.path.insert(0, ruta)


def _es_entorno_android() -> bool:
    if "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ:
        return True
    try:
        from kivy.utils import platform

        return platform == "android"
    except ImportError:
        return False


def _configurar_bd_android(app_kivy) -> None:
    """Fija `CENTS_DB_PATH` en `user_data_dir/cents.db` cuando corre en Android."""
    if not _es_entorno_android():
        return

    directorio_datos = (
        getattr(app_kivy, "user_data_dir", None)
        or os.environ.get("ANDROID_PRIVATE")
        or os.path.expanduser("~")
    )
    os.makedirs(directorio_datos, exist_ok=True)
    ruta_bd = os.path.join(directorio_datos, "cents.db")
    os.environ["CENTS_DB_PATH"] = ruta_bd


def _iniciar_backend_embebido():
    """Levanta Flask en un hilo daemon usando puerto dinámico asignado por el SO."""
    from werkzeug.serving import make_server
    from app.main import crear_app

    aplicacion = crear_app()
    try:
        puerto_solicitado = int(os.environ.get("CENTS_PORT", "0") or "0")
    except ValueError:
        puerto_solicitado = 0

    servidor = make_server("127.0.0.1", puerto_solicitado, aplicacion, threaded=True)
    puerto_real = servidor.server_port
    os.environ["CENTS_API_URL"] = f"http://127.0.0.1:{puerto_real}/api"

    hilo_servidor = threading.Thread(
        target=servidor.serve_forever,
        name="cents-flask-backend",
        daemon=True,
    )
    hilo_servidor.start()
    return servidor


def main() -> None:
    from principal import AplicacionCents

    app_kivy = AplicacionCents()
    _configurar_bd_android(app_kivy)

    servidor = _iniciar_backend_embebido()
    try:
        app_kivy.run()
    finally:
        if servidor is not None:
            servidor.shutdown()
            servidor.server_close()


if __name__ == "__main__":
    main()
