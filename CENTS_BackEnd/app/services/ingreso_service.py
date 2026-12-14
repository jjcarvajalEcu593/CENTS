"""Servicio de ingresos sobre SQLite: listado paginado, filtros, resumen, CRUD y exportación CSV/PDF."""

from datetime import date
from typing import Optional

from app.core.errores import ErrorAPI
from app.core.utilidades import (
    formatear_fecha,
    generar_csv,
    generar_pdf_secciones,
    normalizar_fecha,
    paginar,
)
from app.database import obtener_bd
from app.models.entidades import CATEGORIAS_INGRESO_DEFECTO, METODOS_INGRESO_DEFECTO
from app.repositories import sqlite_repo
from app.services import filtrar_transacciones, opciones_unicas


def _validar_fecha_o_hoy(fecha_str: Optional[str]) -> str:
    if not fecha_str:
        return formatear_fecha(date.today())
    try:
        return normalizar_fecha(fecha_str)
    except ValueError as exc:
        raise ErrorAPI(400, str(exc)) from exc


def _row_a_ingreso(row) -> dict:
    return {
        "id": row["id"],
        "fecha": row["fecha"],
        "descripcion": row["descripcion"],
        "categoria": row["categoria"],
        "metodo": row["metodo"],
        "monto": round(float(row["monto"]), 2),
        "notas": row["notas"] or "",
        "comprobante": row["comprobante"],
    }


def _cargar_y_filtrar(conn, user_id: str, busqueda, mes, categoria, metodo):
    rows = conn.execute("SELECT * FROM ingresos WHERE usuario_id = ?", (user_id,)).fetchall()
    ingresos = [_row_a_ingreso(r) for r in rows]
    try:
        filtrados = filtrar_transacciones(
            ingresos,
            busqueda=busqueda,
            mes=mes,
            categoria=categoria,
            metodo=metodo,
        )
    except ValueError as exc:
        raise ErrorAPI(400, str(exc)) from exc
    return ingresos, filtrados


def obtener_resumen_ingresos(user_id: str) -> dict:
    with obtener_bd() as conn:
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")
        return {
            "total_ingresado": round(float(usuario["total_ingresado"]), 2),
            "ingreso_promedio_diario": round(float(usuario["ingreso_promedio_diario"]), 2),
            "ingreso_mes_actual": round(float(usuario["ingreso_mes_actual"]), 2),
        }


def listar_ingresos(
    user_id: str,
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    categoria: Optional[str] = None,
    metodo: Optional[str] = None,
    pagina: int = 1,
    tamano: int = 7,
) -> dict:
    with obtener_bd() as conn:
        ingresos, filtrados = _cargar_y_filtrar(conn, user_id, busqueda, mes, categoria, metodo)
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")
        resumen = {
            "total_ingresado": round(float(usuario["total_ingresado"]), 2),
            "ingreso_promedio_diario": round(float(usuario["ingreso_promedio_diario"]), 2),
            "ingreso_mes_actual": round(float(usuario["ingreso_mes_actual"]), 2),
        }
    paginado = paginar(filtrados, pagina, tamano)
    return {
        **paginado,
        "resumen": resumen,
        "categorias_disponibles": opciones_unicas(CATEGORIAS_INGRESO_DEFECTO, ingresos, "categoria"),
        "metodos_disponibles": opciones_unicas(METODOS_INGRESO_DEFECTO, ingresos, "metodo"),
    }


def obtener_ingreso(user_id: str, ingreso_id: int) -> dict:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM ingresos WHERE id = ? AND usuario_id = ?",
            (ingreso_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Ingreso no encontrado.")
        return _row_a_ingreso(row)


def crear_ingreso(
    user_id: str,
    descripcion: str,
    monto: float,
    categoria: str = "Salario",
    metodo: str = "Transferencia",
    fecha: Optional[str] = None,
    notas: str = "",
    comprobante: Optional[str] = None,
) -> dict:
    fecha_norm = _validar_fecha_o_hoy(fecha)
    monto_red = round(float(monto), 2)
    with obtener_bd() as conn:
        cur = conn.execute(
            """
            INSERT INTO ingresos (usuario_id, fecha, descripcion, categoria, metodo, monto, notas, comprobante)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, fecha_norm, descripcion.strip(), categoria.strip(), metodo.strip(), monto_red, notas.strip(), comprobante),
        )
        conn.execute(
            """
            UPDATE usuarios
            SET total_ingresado = ROUND(total_ingresado + ?, 2),
                ingreso_mes_actual = ROUND(ingreso_mes_actual + ?, 2)
            WHERE id = ?
            """,
            (monto_red, monto_red, user_id),
        )
        row = conn.execute("SELECT * FROM ingresos WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _row_a_ingreso(row)


def actualizar_ingreso(user_id: str, ingreso_id: int, cambios: dict) -> dict:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM ingresos WHERE id = ? AND usuario_id = ?",
            (ingreso_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Ingreso no encontrado.")
        viejo = _row_a_ingreso(row)

        nueva_fecha = _validar_fecha_o_hoy(cambios["fecha"]) if cambios.get("fecha") is not None else viejo["fecha"]
        nuevo_monto = round(float(cambios["monto"]), 2) if cambios.get("monto") is not None else viejo["monto"]
        nueva_cat = (cambios.get("categoria") or viejo["categoria"]).strip()
        nueva_desc = (cambios.get("descripcion") or viejo["descripcion"]).strip()
        nuevo_met = (cambios.get("metodo") or viejo["metodo"]).strip()
        nuevas_notas = (cambios["notas"] if cambios.get("notas") is not None else viejo["notas"]).strip()
        nuevo_comp = cambios["comprobante"] if "comprobante" in cambios else viejo["comprobante"]

        conn.execute(
            """
            UPDATE usuarios
            SET total_ingresado = ROUND(MAX(0.0, total_ingresado - ?), 2),
                ingreso_mes_actual = ROUND(MAX(0.0, ingreso_mes_actual - ?), 2)
            WHERE id = ?
            """,
            (viejo["monto"], viejo["monto"], user_id),
        )
        conn.execute(
            """
            UPDATE usuarios
            SET total_ingresado = ROUND(total_ingresado + ?, 2),
                ingreso_mes_actual = ROUND(ingreso_mes_actual + ?, 2)
            WHERE id = ?
            """,
            (nuevo_monto, nuevo_monto, user_id),
        )

        conn.execute(
            """
            UPDATE ingresos
            SET fecha = ?, descripcion = ?, categoria = ?, metodo = ?, monto = ?, notas = ?, comprobante = ?
            WHERE id = ? AND usuario_id = ?
            """,
            (nueva_fecha, nueva_desc, nueva_cat, nuevo_met, nuevo_monto, nuevas_notas, nuevo_comp, ingreso_id, user_id),
        )
        actualizado = conn.execute("SELECT * FROM ingresos WHERE id = ?", (ingreso_id,)).fetchone()
        return _row_a_ingreso(actualizado)


def eliminar_ingreso(user_id: str, ingreso_id: int) -> None:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM ingresos WHERE id = ? AND usuario_id = ?",
            (ingreso_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Ingreso no encontrado.")
        viejo = _row_a_ingreso(row)
        conn.execute("DELETE FROM ingresos WHERE id = ? AND usuario_id = ?", (ingreso_id, user_id))
        conn.execute(
            """
            UPDATE usuarios
            SET total_ingresado = ROUND(MAX(0.0, total_ingresado - ?), 2),
                ingreso_mes_actual = ROUND(MAX(0.0, ingreso_mes_actual - ?), 2)
            WHERE id = ?
            """,
            (viejo["monto"], viejo["monto"], user_id),
        )


def exportar_ingresos_csv(
    user_id: str,
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    categoria: Optional[str] = None,
    metodo: Optional[str] = None,
) -> str:
    with obtener_bd() as conn:
        _, registros = _cargar_y_filtrar(conn, user_id, busqueda, mes, categoria, metodo)
    filas = [
        [i["id"], i["fecha"], i["descripcion"], i["categoria"], i["metodo"], f"{i['monto']:.2f}", i.get("notas", "")]
        for i in registros
    ]
    return generar_csv(["ID", "Fecha", "Descripción", "Categoría", "Método", "Monto", "Notas"], filas)


def exportar_ingresos_pdf(
    user_id: str,
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    categoria: Optional[str] = None,
    metodo: Optional[str] = None,
) -> bytes:
    with obtener_bd() as conn:
        _, registros = _cargar_y_filtrar(conn, user_id, busqueda, mes, categoria, metodo)
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        nombre_u = usuario["nombre"] if usuario else ""
    total_monto = sum(i["monto"] for i in registros)
    return generar_pdf_secciones(
        titulo="CENTS - Historial de Ingresos",
        subtitulo="Reporte de ingresos filtrados",
        resumen=[
            ("Ingresos exportados", str(len(registros))),
            ("Total acumulado", f"$ {total_monto:,.2f}"),
        ],
        secciones=[
            {
                "titulo": "Detalle de ingresos",
                "columnas": [
                    ("FECHA", 95, "left", 14),
                    ("DESCRIPCIÓN", 275, "left", 46),
                    ("CATEGORÍA", 145, "left", 24),
                    ("MÉTODO", 130, "left", 20),
                    ("MONTO", 125, "right", 18),
                ],
                "filas": [
                    [i["fecha"], i["descripcion"], i["categoria"], i["metodo"], f"$ {i['monto']:,.2f}"]
                    for i in registros
                ],
            }
        ],
        usuario=nombre_u,
    )
