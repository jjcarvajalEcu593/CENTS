"""Servicio de inversiones (Renta Fija y Renta Variable) sobre SQLite."""

from datetime import date
from typing import List, Optional, Tuple

from app.core.errores import ErrorAPI
from app.core.utilidades import (
    fecha_orden,
    formatear_fecha,
    generar_csv,
    generar_pdf_secciones,
    mes_de,
    normalizar_fecha,
    paginar,
    parsear_filtro_mes,
)
from app.database import obtener_bd
from app.repositories import sqlite_repo


def _validar_fecha_o_hoy(fecha_str: Optional[str]) -> str:
    if not fecha_str:
        return formatear_fecha(date.today())
    try:
        return normalizar_fecha(fecha_str)
    except ValueError as exc:
        raise ErrorAPI(400, str(exc)) from exc


def _normalizar_tasa(tasa: str) -> str:
    t = tasa.strip()
    return t if t.endswith("%") else f"{t}%"


def _row_a_fija(row) -> dict:
    return {
        "id": row["id"],
        "fecha": row["fecha"],
        "descripcion": row["descripcion"],
        "entidad": row["entidad"],
        "tasa": row["tasa"],
        "dias": row["dias"],
        "comision": round(float(row["comision"]), 2),
        "monto": round(float(row["monto"]), 2),
    }


def _row_a_variable(row) -> dict:
    return {
        "id": row["id"],
        "fecha": row["fecha"],
        "accion": row["accion"],
        "broker": row["broker"],
        "costo": round(float(row["costo"]), 2),
        "cantidad": int(row["cantidad"]),
        "monto": round(float(row["monto"]), 2),
        "comision": round(float(row["comision"]), 2),
        "costo_total": round(float(row["costo_total"]), 2),
    }


def _pasa_filtros(
    item: dict,
    campos_busqueda: Tuple[str, ...],
    entidad_item: str,
    busqueda: Optional[str],
    clave_mes: Optional[Tuple[int, int]],
    entidad: Optional[str],
    monto_min: Optional[float],
    monto_max: Optional[float],
) -> bool:
    q = (busqueda or "").strip().lower()
    if q and not any(q in str(item.get(c, "")).lower() for c in campos_busqueda):
        return False
    if clave_mes is not None and mes_de(item["fecha"]) != clave_mes:
        return False
    if entidad is not None and entidad_item.lower() != entidad.strip().lower():
        return False
    if monto_min is not None and item["monto"] < monto_min:
        return False
    if monto_max is not None and item["monto"] >= monto_max:
        return False
    return True


def _filtrar_ambas(
    conn,
    user_id: str,
    busqueda: Optional[str],
    mes: Optional[str],
    entidad: Optional[str],
    monto_min: Optional[float],
    monto_max: Optional[float],
) -> Tuple[List[dict], List[dict], List[dict], List[dict]]:
    try:
        clave_mes = parsear_filtro_mes(mes)
    except ValueError as exc:
        raise ErrorAPI(400, str(exc)) from exc

    todas_fija = [_row_a_fija(r) for r in conn.execute("SELECT * FROM inversiones_renta_fija WHERE usuario_id = ?", (user_id,)).fetchall()]
    todas_var = [_row_a_variable(r) for r in conn.execute("SELECT * FROM inversiones_renta_variable WHERE usuario_id = ?", (user_id,)).fetchall()]

    fija = [
        i for i in todas_fija
        if _pasa_filtros(i, ("descripcion", "entidad"), i["entidad"], busqueda, clave_mes, entidad, monto_min, monto_max)
    ]
    variable = [
        i for i in todas_var
        if _pasa_filtros(i, ("accion", "broker"), i["broker"], busqueda, clave_mes, entidad, monto_min, monto_max)
    ]
    fija.sort(key=lambda r: (fecha_orden(r["fecha"]), r["id"]), reverse=True)
    variable.sort(key=lambda r: (fecha_orden(r["fecha"]), r["id"]), reverse=True)
    return todas_fija, todas_var, fija, variable


def listar_inversiones(
    user_id: str,
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    entidad: Optional[str] = None,
    monto_min: Optional[float] = None,
    monto_max: Optional[float] = None,
    pagina_fija: int = 1,
    tamano_fija: int = 5,
    pagina_variable: int = 1,
    tamano_variable: int = 5,
) -> dict:
    with obtener_bd() as conn:
        todas_fija, todas_var, fija, variable = _filtrar_ambas(
            conn, user_id, busqueda, mes, entidad, monto_min, monto_max
        )
    entidades = {i["entidad"] for i in todas_fija} | {i["broker"] for i in todas_var}
    return {
        "renta_fija": paginar(fija, pagina_fija, tamano_fija),
        "renta_variable": paginar(variable, pagina_variable, tamano_variable),
        "entidades_disponibles": sorted(entidades, key=str.lower),
        "total_invertido_fija": round(sum(i["monto"] for i in fija), 2),
        "total_invertido_variable": round(sum(i["costo_total"] for i in variable), 2),
    }


def crear_inversion_fija(
    user_id: str,
    descripcion: str,
    entidad: str,
    tasa: str,
    dias: int,
    monto: float,
    comision: float = 0.0,
    fecha: Optional[str] = None,
) -> dict:
    with obtener_bd() as conn:
        cur = conn.execute(
            """
            INSERT INTO inversiones_renta_fija (usuario_id, fecha, descripcion, entidad, tasa, dias, comision, monto)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                _validar_fecha_o_hoy(fecha),
                descripcion.strip(),
                entidad.strip(),
                _normalizar_tasa(tasa),
                str(dias),
                round(float(comision), 2),
                round(float(monto), 2),
            ),
        )
        row = conn.execute("SELECT * FROM inversiones_renta_fija WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _row_a_fija(row)


def actualizar_inversion_fija(user_id: str, inversion_id: int, cambios: dict) -> dict:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM inversiones_renta_fija WHERE id = ? AND usuario_id = ?",
            (inversion_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Inversión de renta fija no encontrada.")

        fecha = _validar_fecha_o_hoy(cambios["fecha"]) if cambios.get("fecha") is not None else row["fecha"]
        desc = (cambios.get("descripcion") or row["descripcion"]).strip()
        entidad = (cambios.get("entidad") or row["entidad"]).strip()
        tasa = _normalizar_tasa(cambios["tasa"]) if cambios.get("tasa") is not None else row["tasa"]
        dias = str(cambios["dias"]) if cambios.get("dias") is not None else row["dias"]
        comision = round(float(cambios["comision"]), 2) if cambios.get("comision") is not None else float(row["comision"])
        monto = round(float(cambios["monto"]), 2) if cambios.get("monto") is not None else float(row["monto"])

        conn.execute(
            """
            UPDATE inversiones_renta_fija
            SET fecha = ?, descripcion = ?, entidad = ?, tasa = ?, dias = ?, comision = ?, monto = ?
            WHERE id = ? AND usuario_id = ?
            """,
            (fecha, desc, entidad, tasa, dias, comision, monto, inversion_id, user_id),
        )
        actualizado = conn.execute("SELECT * FROM inversiones_renta_fija WHERE id = ?", (inversion_id,)).fetchone()
        return _row_a_fija(actualizado)


def eliminar_inversion_fija(user_id: str, inversion_id: int) -> None:
    with obtener_bd() as conn:
        cur = conn.execute(
            "DELETE FROM inversiones_renta_fija WHERE id = ? AND usuario_id = ?",
            (inversion_id, user_id),
        )
        if cur.rowcount == 0:
            raise ErrorAPI(404, "Inversión de renta fija no encontrada.")


def crear_inversion_variable(
    user_id: str,
    accion: str,
    broker: str,
    costo: float,
    cantidad: int,
    monto: Optional[float] = None,
    comision: float = 0.0,
    costo_total: Optional[float] = None,
    fecha: Optional[str] = None,
) -> dict:
    monto_calc = round(float(monto) if monto is not None else float(costo) * int(cantidad), 2)
    com_calc = round(float(comision), 2)
    tot_calc = round(float(costo_total) if costo_total is not None else monto_calc + com_calc, 2)

    with obtener_bd() as conn:
        cur = conn.execute(
            """
            INSERT INTO inversiones_renta_variable (
                usuario_id, fecha, accion, broker, costo, cantidad, monto, comision, costo_total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                _validar_fecha_o_hoy(fecha),
                accion.strip(),
                broker.strip(),
                round(float(costo), 2),
                int(cantidad),
                monto_calc,
                com_calc,
                tot_calc,
            ),
        )
        row = conn.execute("SELECT * FROM inversiones_renta_variable WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _row_a_variable(row)


def actualizar_inversion_variable(user_id: str, inversion_id: int, cambios: dict) -> dict:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM inversiones_renta_variable WHERE id = ? AND usuario_id = ?",
            (inversion_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Inversión de renta variable no encontrada.")

        fecha = _validar_fecha_o_hoy(cambios["fecha"]) if cambios.get("fecha") is not None else row["fecha"]
        accion = (cambios.get("accion") or row["accion"]).strip()
        broker = (cambios.get("broker") or row["broker"]).strip()
        costo = round(float(cambios["costo"]), 2) if cambios.get("costo") is not None else float(row["costo"])
        cantidad = int(cambios["cantidad"]) if cambios.get("cantidad") is not None else int(row["cantidad"])
        monto = round(float(cambios["monto"]), 2) if cambios.get("monto") is not None else float(row["monto"])
        comision = round(float(cambios["comision"]), 2) if cambios.get("comision") is not None else float(row["comision"])
        costo_total = round(float(cambios["costo_total"]), 2) if cambios.get("costo_total") is not None else float(row["costo_total"])

        conn.execute(
            """
            UPDATE inversiones_renta_variable
            SET fecha = ?, accion = ?, broker = ?, costo = ?, cantidad = ?, monto = ?, comision = ?, costo_total = ?
            WHERE id = ? AND usuario_id = ?
            """,
            (fecha, accion, broker, costo, cantidad, monto, comision, costo_total, inversion_id, user_id),
        )
        actualizado = conn.execute("SELECT * FROM inversiones_renta_variable WHERE id = ?", (inversion_id,)).fetchone()
        return _row_a_variable(actualizado)


def eliminar_inversion_variable(user_id: str, inversion_id: int) -> None:
    with obtener_bd() as conn:
        cur = conn.execute(
            "DELETE FROM inversiones_renta_variable WHERE id = ? AND usuario_id = ?",
            (inversion_id, user_id),
        )
        if cur.rowcount == 0:
            raise ErrorAPI(404, "Inversión de renta variable no encontrada.")


def exportar_inversiones_csv(
    user_id: str,
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    entidad: Optional[str] = None,
    monto_min: Optional[float] = None,
    monto_max: Optional[float] = None,
) -> str:
    with obtener_bd() as conn:
        _, _, fija, variable = _filtrar_ambas(conn, user_id, busqueda, mes, entidad, monto_min, monto_max)
    filas = [
        ["Renta Fija", i["id"], i["fecha"], i["descripcion"], i["entidad"], i["tasa"], i["dias"], "", "", f"{i['monto']:.2f}", f"{i['comision']:.2f}", f"{i['monto'] + i['comision']:.2f}"]
        for i in fija
    ] + [
        ["Renta Variable", i["id"], i["fecha"], i["accion"], i["broker"], "", "", f"{i['costo']:.2f}", i["cantidad"], f"{i['monto']:.2f}", f"{i['comision']:.2f}", f"{i['costo_total']:.2f}"]
        for i in variable
    ]
    return generar_csv(
        ["Tipo", "ID", "Fecha", "Concepto / Acción", "Entidad / Broker", "Tasa", "Días", "Costo Unit.", "Cantidad", "Monto", "Comisión", "Costo Total"],
        filas,
    )


def exportar_inversiones_pdf(
    user_id: str,
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    entidad: Optional[str] = None,
    monto_min: Optional[float] = None,
    monto_max: Optional[float] = None,
) -> bytes:
    with obtener_bd() as conn:
        _, _, fija, variable = _filtrar_ambas(conn, user_id, busqueda, mes, entidad, monto_min, monto_max)
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        nombre_u = usuario["nombre"] if usuario else ""
    total_fija = sum(i["monto"] for i in fija)
    total_var = sum(i["costo_total"] for i in variable)
    return generar_pdf_secciones(
        titulo="CENTS - Historial de Inversiones",
        subtitulo="Portafolio de Renta Fija y Renta Variable",
        resumen=[
            ("Renta Fija", f"{len(fija)} movs. ($ {total_fija:,.2f})"),
            ("Renta Variable", f"{len(variable)} movs. ($ {total_var:,.2f})"),
        ],
        secciones=[
            {
                "titulo": "Inversiones de Renta Fija",
                "columnas": [
                    ("FECHA", 85, "left", 14),
                    ("DESCRIPCIÓN", 195, "left", 34),
                    ("ENTIDAD", 165, "left", 26),
                    ("TASA", 65, "left", 10),
                    ("DÍAS", 60, "left", 10),
                    ("COMISIÓN", 85, "right", 12),
                    ("MONTO", 115, "right", 16),
                ],
                "filas": [
                    [i["fecha"], i["descripcion"], i["entidad"], i["tasa"], str(i["dias"]), f"$ {i['comision']:,.2f}", f"$ {i['monto']:,.2f}"]
                    for i in fija
                ],
            },
            {
                "titulo": "Inversiones de Renta Variable",
                "columnas": [
                    ("FECHA", 82, "left", 14),
                    ("ACCIÓN", 198, "left", 32),
                    ("BROKER", 105, "left", 16),
                    ("COSTO", 65, "right", 10),
                    ("CANT", 50, "right", 8),
                    ("MONTO", 90, "right", 14),
                    ("COMISIÓN", 80, "right", 12),
                    ("TOTAL", 100, "right", 14),
                ],
                "filas": [
                    [
                        i["fecha"],
                        i["accion"],
                        i["broker"],
                        f"${i['costo']:.2f}",
                        str(i["cantidad"]),
                        f"${i['monto']:,.2f}",
                        f"${i['comision']:,.2f}",
                        f"${i['costo_total']:,.2f}",
                    ]
                    for i in variable
                ],
            },
        ],
        usuario=nombre_u,
    )
