"""Blueprint de gastos."""

from flask import Blueprint, jsonify, request

from app.core.dependencias import obtener_usuario_actual_id
from app.core.errores import (
    ErrorAPI,
    numero_valido,
    obtener_json_cuerpo,
    texto_opcional,
    texto_requerido,
)
from app.routers import query_int, respuesta_csv, respuesta_pdf
from app.services import gasto_service

bp = Blueprint("gastos", __name__, url_prefix="/gastos")


@bp.get("")
def listar_gastos():
    user_id = obtener_usuario_actual_id()
    return jsonify(
        gasto_service.listar_gastos(
            user_id,
            busqueda=request.args.get("busqueda"),
            mes=request.args.get("mes"),
            categoria=request.args.get("categoria"),
            metodo=request.args.get("metodo"),
            pagina=query_int("pagina", 1, minimo=1),
            tamano=query_int("tamano", 10, minimo=1, maximo=100),
        )
    ), 200


@bp.get("/exportar")
def exportar_gastos():
    user_id = obtener_usuario_actual_id()
    formato = request.args.get("formato", "csv").strip().lower()
    busqueda = request.args.get("busqueda")
    mes = request.args.get("mes")
    categoria = request.args.get("categoria")
    metodo = request.args.get("metodo")
    if formato == "pdf":
        return respuesta_pdf(
            gasto_service.exportar_gastos_pdf(user_id, busqueda, mes, categoria, metodo),
            "historial_gastos.pdf",
        )
    if formato != "csv":
        raise ErrorAPI(422, "El parámetro 'formato' debe ser 'csv' o 'pdf'.")
    return respuesta_csv(
        gasto_service.exportar_gastos_csv(user_id, busqueda, mes, categoria, metodo),
        "historial_gastos.csv",
    )


@bp.get("/<int:gasto_id>")
def obtener_gasto(gasto_id: int):
    user_id = obtener_usuario_actual_id()
    return jsonify(gasto_service.obtener_gasto(user_id, gasto_id)), 200


@bp.post("")
def crear_gasto():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    descripcion = texto_requerido(datos, "descripcion", "descripcion", 1, 200)
    monto = numero_valido(datos, "monto", "monto", mayor_que=0.0)
    categoria = texto_opcional(datos, "categoria", "Alimentación", 60) or "Alimentación"
    metodo = texto_opcional(datos, "metodo", "Tarjeta", 40) or "Tarjeta"
    fecha = datos.get("fecha")
    notas = texto_opcional(datos, "notas", "", 500)
    comprobante = datos.get("comprobante")
    return jsonify(
        gasto_service.crear_gasto(user_id, descripcion, monto, categoria, metodo, fecha, notas, comprobante)
    ), 201


@bp.put("/<int:gasto_id>")
def actualizar_gasto(gasto_id: int):
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    if "monto" in datos and datos["monto"] is not None:
        numero_valido(datos, "monto", "monto", mayor_que=0.0)
    return jsonify(gasto_service.actualizar_gasto(user_id, gasto_id, datos)), 200


@bp.delete("/<int:gasto_id>")
def eliminar_gasto(gasto_id: int):
    user_id = obtener_usuario_actual_id()
    gasto_service.eliminar_gasto(user_id, gasto_id)
    return "", 204
