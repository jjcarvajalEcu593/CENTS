"""Blueprint de ingresos."""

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
from app.services import ingreso_service

bp = Blueprint("ingresos", __name__, url_prefix="/ingresos")


@bp.get("/resumen")
def resumen_ingresos():
    user_id = obtener_usuario_actual_id()
    return jsonify(ingreso_service.obtener_resumen_ingresos(user_id)), 200


@bp.get("")
def listar_ingresos():
    user_id = obtener_usuario_actual_id()
    return jsonify(
        ingreso_service.listar_ingresos(
            user_id,
            busqueda=request.args.get("busqueda"),
            mes=request.args.get("mes"),
            categoria=request.args.get("categoria"),
            metodo=request.args.get("metodo"),
            pagina=query_int("pagina", 1, minimo=1),
            tamano=query_int("tamano", 7, minimo=1, maximo=100),
        )
    ), 200


@bp.get("/exportar")
def exportar_ingresos():
    user_id = obtener_usuario_actual_id()
    formato = request.args.get("formato", "csv").strip().lower()
    busqueda = request.args.get("busqueda")
    mes = request.args.get("mes")
    categoria = request.args.get("categoria")
    metodo = request.args.get("metodo")
    if formato == "pdf":
        return respuesta_pdf(
            ingreso_service.exportar_ingresos_pdf(user_id, busqueda, mes, categoria, metodo),
            "historial_ingresos.pdf",
        )
    if formato != "csv":
        raise ErrorAPI(422, "El parámetro 'formato' debe ser 'csv' o 'pdf'.")
    return respuesta_csv(
        ingreso_service.exportar_ingresos_csv(user_id, busqueda, mes, categoria, metodo),
        "historial_ingresos.csv",
    )


@bp.get("/<int:ingreso_id>")
def obtener_ingreso(ingreso_id: int):
    user_id = obtener_usuario_actual_id()
    return jsonify(ingreso_service.obtener_ingreso(user_id, ingreso_id)), 200


@bp.post("")
def crear_ingreso():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    descripcion = texto_requerido(datos, "descripcion", "descripcion", 1, 200)
    monto = numero_valido(datos, "monto", "monto", mayor_que=0.0)
    categoria = texto_opcional(datos, "categoria", "Salario", 60) or "Salario"
    metodo = texto_opcional(datos, "metodo", "Transferencia", 40) or "Transferencia"
    fecha = datos.get("fecha")
    notas = texto_opcional(datos, "notas", "", 500)
    comprobante = datos.get("comprobante")
    return jsonify(
        ingreso_service.crear_ingreso(user_id, descripcion, monto, categoria, metodo, fecha, notas, comprobante)
    ), 201


@bp.put("/<int:ingreso_id>")
def actualizar_ingreso(ingreso_id: int):
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    if "monto" in datos and datos["monto"] is not None:
        numero_valido(datos, "monto", "monto", mayor_que=0.0)
    return jsonify(ingreso_service.actualizar_ingreso(user_id, ingreso_id, datos)), 200


@bp.delete("/<int:ingreso_id>")
def eliminar_ingreso(ingreso_id: int):
    user_id = obtener_usuario_actual_id()
    ingreso_service.eliminar_ingreso(user_id, ingreso_id)
    return "", 204
