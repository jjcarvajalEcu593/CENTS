"""Blueprint de configuración, preferencias, notificaciones, seguridad y privacidad."""

from flask import Blueprint, jsonify

from app.core.dependencias import obtener_usuario_actual_id
from app.core.errores import obtener_json_cuerpo
from app.services import configuracion_service

bp = Blueprint("configuracion", __name__, url_prefix="/configuracion")


@bp.get("")
def obtener_configuracion():
    user_id = obtener_usuario_actual_id()
    return jsonify(configuracion_service.obtener_configuracion(user_id)), 200


@bp.put("/preferencias")
def actualizar_preferencias():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    return jsonify(
        configuracion_service.actualizar_preferencias(
            user_id,
            moneda=datos.get("moneda"),
            idioma=datos.get("idioma"),
            tema=datos.get("tema"),
        )
    ), 200


@bp.put("/notificaciones")
def actualizar_notificaciones():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    return jsonify(configuracion_service.actualizar_notificaciones(user_id, datos)), 200


@bp.put("/seguridad")
def actualizar_seguridad():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    return jsonify(configuracion_service.actualizar_seguridad(user_id, datos)), 200


@bp.get("/privacidad")
def obtener_privacidad():
    return jsonify(configuracion_service.obtener_privacidad()), 200
