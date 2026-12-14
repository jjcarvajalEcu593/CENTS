"""Blueprint de categorías."""

from flask import Blueprint, jsonify

from app.core.dependencias import obtener_usuario_actual_id
from app.core.errores import numero_valido, obtener_json_cuerpo, texto_requerido
from app.services import presupuesto_service

bp = Blueprint("categorias", __name__, url_prefix="/categorias")


@bp.get("")
def listar_categorias():
    user_id = obtener_usuario_actual_id()
    return jsonify(presupuesto_service.listar_categorias(user_id)), 200


@bp.post("")
def crear_categoria():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    nombre = texto_requerido(datos, "nombre", "nombre", 1, 60)
    limite = 0.0
    if "limite" in datos and datos["limite"] is not None:
        limite = numero_valido(datos, "limite", "limite", mayor_que=0.0, permitir_cero=True)
    return jsonify(presupuesto_service.crear_categoria(user_id, nombre, limite)), 201


@bp.delete("/<string:nombre>")
def eliminar_categoria(nombre: str):
    user_id = obtener_usuario_actual_id()
    return jsonify(presupuesto_service.eliminar_categoria(user_id, nombre)), 200
