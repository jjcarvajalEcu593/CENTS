"""Blueprints Flask de la API CENTS y helpers de respuesta compartidos."""

from typing import Optional
from flask import Response, request

from app.core.errores import ErrorAPI


def respuesta_csv(contenido_csv: str, nombre_archivo: str) -> Response:
    return Response(
        response=contenido_csv,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )


def respuesta_pdf(contenido_pdf: bytes, nombre_archivo: str) -> Response:
    return Response(
        response=contenido_pdf,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )


def query_int(nombre: str, defecto: int, minimo: int = 1, maximo: Optional[int] = None) -> int:
    bruto = request.args.get(nombre)
    if bruto is None or bruto == "":
        return defecto
    try:
        val = int(bruto)
    except ValueError as exc:
        raise ErrorAPI(422, f"El parámetro '{nombre}' debe ser un número entero.") from exc
    if val < minimo or (maximo is not None and val > maximo):
        raise ErrorAPI(422, f"El parámetro '{nombre}' está fuera del rango permitido.")
    return val


def query_float(nombre: str, minimo: Optional[float] = None) -> Optional[float]:
    bruto = request.args.get(nombre)
    if bruto is None or bruto == "":
        return None
    try:
        val = float(bruto)
    except ValueError as exc:
        raise ErrorAPI(422, f"El parámetro '{nombre}' debe ser numérico.") from exc
    if minimo is not None and val < minimo:
        raise ErrorAPI(422, f"El parámetro '{nombre}' debe ser mayor o igual a {minimo}.")
    return val
