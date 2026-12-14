from typing import Optional
from flask import Blueprint, Flask, jsonify

from app.core.config import config
from app.core.errores import ErrorAPI
from app.database import inicializar_bd
from app.routers import (
    auth,
    categorias,
    configuracion,
    consejos,
    dashboard,
    gastos,
    ingresos,
    inversiones,
    presupuestos,
    usuario,
)


def crear_app(ruta_bd: Optional[str] = None, sembrar_demo: bool = True) -> Flask:
    """Crea y configura la aplicación Flask con SQLite."""
    aplicacion = Flask(__name__)
    aplicacion.json.ensure_ascii = False  # type: ignore[attr-defined]

    inicializar_bd(ruta_bd=ruta_bd, sembrar_demo=sembrar_demo)

    api_bp = Blueprint("api", __name__, url_prefix=config.prefijo_api)
    for sub_bp in (
        auth.bp,
        usuario.bp,
        configuracion.bp,
        dashboard.bp,
        gastos.bp,
        ingresos.bp,
        presupuestos.bp,
        categorias.bp,
        inversiones.bp,
        consejos.bp,
    ):
        api_bp.register_blueprint(sub_bp)

    aplicacion.register_blueprint(api_bp)

    @aplicacion.errorhandler(ErrorAPI)
    def manejar_error_api(error: ErrorAPI):
        return jsonify({"detail": error.detail}), error.status_code

    @aplicacion.get("/")
    def inicio():
        return jsonify({
            "mensaje": "Bienvenido al Backend de CENTS",
            "estado": "Servidor funcionando correctamente",
            "framework": "Flask",
            "base_de_datos": "SQLite (local)",
            "prefijo_api": config.prefijo_api,
        }), 200

    return aplicacion


app = crear_app()


if __name__ == "__main__":
    app.run(host=config.host, port=config.puerto, debug=True)
