"""Blueprint de inversiones (Renta Fija y Renta Variable)."""

from flask import Blueprint, jsonify, request

from app.core.dependencias import obtener_usuario_actual_id
from app.core.errores import (
    ErrorAPI,
    entero_valido,
    numero_valido,
    obtener_json_cuerpo,
    texto_requerido,
)
from app.routers import query_float, query_int, respuesta_csv, respuesta_pdf
from app.services import inversion_service

bp = Blueprint("inversiones", __name__, url_prefix="/inversiones")


@bp.get("")
def listar_inversiones():
    user_id = obtener_usuario_actual_id()
    return jsonify(
        inversion_service.listar_inversiones(
            user_id,
            busqueda=request.args.get("busqueda"),
            mes=request.args.get("mes"),
            entidad=request.args.get("entidad"),
            monto_min=query_float("monto_min", minimo=0.0),
            monto_max=query_float("monto_max", minimo=0.01),
            pagina_fija=query_int("pagina_fija", 1, minimo=1),
            tamano_fija=query_int("tamano_fija", 5, minimo=1, maximo=100),
            pagina_variable=query_int("pagina_variable", 1, minimo=1),
            tamano_variable=query_int("tamano_variable", 5, minimo=1, maximo=100),
        )
    ), 200


@bp.get("/exportar")
def exportar_inversiones():
    user_id = obtener_usuario_actual_id()
    formato = request.args.get("formato", "csv").strip().lower()
    busqueda = request.args.get("busqueda")
    mes = request.args.get("mes")
    entidad = request.args.get("entidad")
    monto_min = query_float("monto_min", minimo=0.0)
    monto_max = query_float("monto_max", minimo=0.01)

    if formato == "pdf":
        return respuesta_pdf(
            inversion_service.exportar_inversiones_pdf(user_id, busqueda, mes, entidad, monto_min, monto_max),
            "historial_inversiones.pdf",
        )
    if formato != "csv":
        raise ErrorAPI(422, "El parámetro 'formato' debe ser 'csv' o 'pdf'.")
    return respuesta_csv(
        inversion_service.exportar_inversiones_csv(user_id, busqueda, mes, entidad, monto_min, monto_max),
        "historial_inversiones.csv",
    )


@bp.post("/renta-fija")
def crear_inversion_fija():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    descripcion = texto_requerido(datos, "descripcion", "descripcion", 1, 160)
    entidad = texto_requerido(datos, "entidad", "entidad", 1, 120)
    tasa = texto_requerido(datos, "tasa", "tasa", 1, 20)
    dias = entero_valido(datos, "dias", "dias", minimo=1)
    comision = (
        numero_valido(datos, "comision", "comision", mayor_que=0.0, permitir_cero=True)
        if datos.get("comision") is not None else 0.0
    )
    monto = numero_valido(datos, "monto", "monto", mayor_que=0.0)
    return jsonify(
        inversion_service.crear_inversion_fija(user_id, descripcion, entidad, tasa, dias, monto, comision, datos.get("fecha"))
    ), 201


@bp.put("/renta-fija/<int:inversion_id>")
def actualizar_inversion_fija(inversion_id: int):
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    if "dias" in datos and datos["dias"] is not None:
        entero_valido(datos, "dias", "dias", minimo=1)
    if "comision" in datos and datos["comision"] is not None:
        numero_valido(datos, "comision", "comision", mayor_que=0.0, permitir_cero=True)
    if "monto" in datos and datos["monto"] is not None:
        numero_valido(datos, "monto", "monto", mayor_que=0.0)
    return jsonify(inversion_service.actualizar_inversion_fija(user_id, inversion_id, datos)), 200


@bp.delete("/renta-fija/<int:inversion_id>")
def eliminar_inversion_fija(inversion_id: int):
    user_id = obtener_usuario_actual_id()
    inversion_service.eliminar_inversion_fija(user_id, inversion_id)
    return "", 204


@bp.post("/renta-variable")
def crear_inversion_variable():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    accion = texto_requerido(datos, "accion", "accion", 1, 160)
    broker = texto_requerido(datos, "broker", "broker", 1, 100)
    costo = numero_valido(datos, "costo", "costo", mayor_que=0.0)
    cantidad = entero_valido(datos, "cantidad", "cantidad", minimo=1)
    monto = numero_valido(datos, "monto", "monto", mayor_que=0.0) if datos.get("monto") is not None else None
    comision = (
        numero_valido(datos, "comision", "comision", mayor_que=0.0, permitir_cero=True)
        if datos.get("comision") is not None else 0.0
    )
    costo_total = (
        numero_valido(datos, "costo_total", "costo_total", mayor_que=0.0, permitir_cero=True)
        if datos.get("costo_total") is not None else None
    )
    return jsonify(
        inversion_service.crear_inversion_variable(
            user_id, accion, broker, costo, cantidad, monto, comision, costo_total, datos.get("fecha")
        )
    ), 201


@bp.put("/renta-variable/<int:inversion_id>")
def actualizar_inversion_variable(inversion_id: int):
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    if "costo" in datos and datos["costo"] is not None:
        numero_valido(datos, "costo", "costo", mayor_que=0.0)
    if "cantidad" in datos and datos["cantidad"] is not None:
        entero_valido(datos, "cantidad", "cantidad", minimo=1)
    if "monto" in datos and datos["monto"] is not None:
        numero_valido(datos, "monto", "monto", mayor_que=0.0)
    if "comision" in datos and datos["comision"] is not None:
        numero_valido(datos, "comision", "comision", mayor_que=0.0, permitir_cero=True)
    if "costo_total" in datos and datos["costo_total"] is not None:
        numero_valido(datos, "costo_total", "costo_total", mayor_que=0.0, permitir_cero=True)
    return jsonify(inversion_service.actualizar_inversion_variable(user_id, inversion_id, datos)), 200


@bp.delete("/renta-variable/<int:inversion_id>")
def eliminar_inversion_variable(inversion_id: int):
    user_id = obtener_usuario_actual_id()
    inversion_service.eliminar_inversion_variable(user_id, inversion_id)
    return "", 204
