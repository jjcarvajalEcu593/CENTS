"""
Servicios de negocio de CENTS y utilidades compartidas entre módulos.
"""

from typing import Iterable, List, Optional, Tuple

from app.core.utilidades import fecha_orden, mes_de, parsear_filtro_mes


def opciones_unicas(base: Iterable[str], registros: Iterable[dict], campo: str) -> List[str]:
    """Combina opciones fijas con valores presentes en registros sin duplicados."""
    vistos = list(base)
    for r in registros:
        val = r.get(campo)
        if val and val not in vistos:
            vistos.append(val)
    return vistos


def filtrar_transacciones(
    registros: List[dict],
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    categoria: Optional[str] = None,
    metodo: Optional[str] = None,
) -> List[dict]:
    """Filtra ingresos o gastos por búsqueda, mes, categoría y método; ordena del más reciente al más antiguo."""
    clave_mes: Optional[Tuple[int, int]] = parsear_filtro_mes(mes)
    q = (busqueda or "").strip().lower()
    resultado = []
    for item in registros:
        if q and q not in item["descripcion"].lower() and q not in item["categoria"].lower():
            continue
        if categoria is not None and item["categoria"].lower() != categoria.strip().lower():
            continue
        if metodo is not None and item["metodo"].lower() != metodo.strip().lower():
            continue
        if clave_mes is not None and mes_de(item["fecha"]) != clave_mes:
            continue
        resultado.append(item)
    return sorted(resultado, key=lambda r: (fecha_orden(r["fecha"]), r["id"]), reverse=True)
