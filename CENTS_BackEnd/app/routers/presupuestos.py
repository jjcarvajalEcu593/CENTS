"""Blueprint de presupuestos y alertas."""

from flask import Blueprint, jsonify, request

from app.core.dependencias import obtener_usuario_actual_id
from app.core.errores import (
    numero_valido,
    obtener_json_cuerpo,
    texto_opcional,
    texto_requerido,
)
from app.services import presupuesto_service

bp = Blueprint("presupuestos", __name__, url_prefix="/presupuestos")


@bp.get("/alertas")
def alertas_presupuestos():
    user_id = obtener_usuario_actual_id()
    return jsonify(presupuesto_service.obtener_alertas_presupuesto(user_id)), 200


@bp.get("")
def listar_presupuestos():
    user_id = obtener_usuario_actual_id()
    categoria = request.args.get("categoria")
    return jsonify(presupuesto_service.obtener_resumen_presupuestos(user_id, categoria)), 200


@bp.post("")
def crear_presupuesto():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    nombre = texto_requerido(datos, "nombre", "nombre", 1, 120)
    categoria = texto_requerido(datos, "categoria", "categoria", 1, 60)
    limite = numero_valido(datos, "limite", "limite", mayor_que=0.0)
    periodo = texto_opcional(datos, "periodo", "Mensual", 40) or "Mensual"
    mes_inicio = texto_opcional(datos, "mes_inicio", "Noviembre 2026", 40) or "Noviembre 2026"
    descripcion = texto_opcional(datos, "descripcion", "", 300)
    return jsonify(
        presupuesto_service.crear_presupuesto(user_id, nombre, categoria, limite, periodo, mes_inicio, descripcion)
    ), 201


@bp.put("/<int:presupuesto_id>")
def actualizar_presupuesto(presupuesto_id: int):
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    if "limite" in datos and datos["limite"] is not None:
        numero_valido(datos, "limite", "limite", mayor_que=0.0)
    return jsonify(presupuesto_service.actualizar_presupuesto(user_id, presupuesto_id, datos)), 200


@bp.delete("/<int:presupuesto_id>")
def eliminar_presupuesto(presupuesto_id: int):
    user_id = obtener_usuario_actual_id()
    presupuesto_service.eliminar_presupuesto(user_id, presupuesto_id)
    return "", 204
