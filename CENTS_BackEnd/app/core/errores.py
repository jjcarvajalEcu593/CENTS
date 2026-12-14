"""Excepciones HTTP y helpers de validación para Flask."""

from typing import Any, Dict
from flask import request


class ErrorAPI(Exception):
    """Error controlado que el manejador global de Flask serializa como JSON."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def obtener_json_cuerpo() -> Dict[str, Any]:
    """Lee el cuerpo JSON de la petición y valida que sea un objeto."""
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise ErrorAPI(400, "El cuerpo de la petición debe ser un objeto JSON válido.")
    return datos


def texto_requerido(datos: Dict[str, Any], campo: str, etiqueta: str, min_len: int = 1, max_len: int = 200) -> str:
    valor = datos.get(campo)
    if not isinstance(valor, str) or len(valor.strip()) < min_len:
        raise ErrorAPI(422, f"El campo '{etiqueta}' es obligatorio y debe tener al menos {min_len} carácter(es).")
    limpio = valor.strip()
    if len(limpio) > max_len:
        raise ErrorAPI(422, f"El campo '{etiqueta}' supera el máximo de {max_len} caracteres.")
    return limpio


def texto_opcional(datos: Dict[str, Any], campo: str, defecto: str = "", max_len: int = 500) -> str:
    if campo not in datos or datos[campo] is None:
        return defecto
    valor = str(datos[campo]).strip()
    if len(valor) > max_len:
        raise ErrorAPI(422, f"El campo '{campo}' supera el máximo de {max_len} caracteres.")
    return valor


def numero_valido(
    datos: Dict[str, Any],
    campo: str,
    etiqueta: str,
    mayor_que: float = 0.0,
    permitir_cero: bool = False,
) -> float:
    valor = datos.get(campo)
    if valor is None or isinstance(valor, bool):
        raise ErrorAPI(422, f"El campo '{etiqueta}' es obligatorio y debe ser numérico.")
    try:
        num = float(valor)
    except (TypeError, ValueError) as exc:
        raise ErrorAPI(422, f"El campo '{etiqueta}' debe ser un número válido.") from exc
    if permitir_cero:
        if num < mayor_que:
            raise ErrorAPI(422, f"El campo '{etiqueta}' debe ser mayor o igual a {mayor_que}.")
    elif num <= mayor_que:
        raise ErrorAPI(422, f"El campo '{etiqueta}' debe ser mayor que {mayor_que}.")
    return num


def entero_valido(datos: Dict[str, Any], campo: str, etiqueta: str, minimo: int = 1) -> int:
    valor = datos.get(campo)
    if valor is None or isinstance(valor, bool):
        raise ErrorAPI(422, f"El campo '{etiqueta}' es obligatorio y debe ser un número entero.")
    try:
        num = int(valor)
    except (TypeError, ValueError) as exc:
        raise ErrorAPI(422, f"El campo '{etiqueta}' debe ser un número entero válido.") from exc
    if num < minimo:
        raise ErrorAPI(422, f"El campo '{etiqueta}' debe ser mayor o igual a {minimo}.")
    return num
