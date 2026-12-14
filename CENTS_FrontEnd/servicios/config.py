"""CENTS - Configuración de la conexión con el back. Define la variable de entorno CENTS_API_URL (p. ej. http://127.0.0.1:8000/api)."""
import os


def obtener_api_url() -> str:
    """Lee `CENTS_API_URL` dinámicamente en tiempo de ejecución."""
    return os.environ.get("CENTS_API_URL", "").rstrip("/")


def obtener_timeout() -> float:
    """Lee `CENTS_API_TIMEOUT` dinámicamente en tiempo de ejecución."""
    try:
        return float(os.environ.get("CENTS_API_TIMEOUT", "10"))
    except ValueError:
        return 10.0


# Compatibilidad para imports directos
API_URL = obtener_api_url()
TIMEOUT = obtener_timeout()


def usa_api() -> bool:
    return bool(obtener_api_url())
