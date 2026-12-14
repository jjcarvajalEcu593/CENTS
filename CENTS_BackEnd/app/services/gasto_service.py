"""Servicio de gastos sobre SQLite: listado paginado, filtros, CRUD y exportación CSV/PDF."""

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
from app.models.entidades import METODOS_GASTO_DEFECTO
from app.repositories import sqlite_repo
from app.services import filtrar_transacciones, opciones_unicas
from app.services.presupuesto_service import (
    evaluar_alerta_presupuesto,
    recalcular_presupuesto_categoria,
)


def _validar_fecha_o_hoy(fecha_str: Optional[str]) -> str:
    if not fecha_str:
        return formatear_fecha(date.today())
    try:
        return normalizar_fecha(fecha_str)
    except ValueError as exc:
        raise ErrorAPI(400, str(exc)) from exc


def _row_a_gasto(row) -> dict:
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
    rows = conn.execute("SELECT * FROM gastos WHERE usuario_id = ?", (user_id,)).fetchall()
    gastos = [_row_a_gasto(r) for r in rows]
    try:
        filtrados = filtrar_transacciones(
            gastos,
            busqueda=busqueda,
            mes=mes,
            categoria=categoria,
            metodo=metodo,
        )
    except ValueError as exc:
        raise ErrorAPI(400, str(exc)) from exc
    return gastos, filtrados


def listar_gastos(
    user_id: str,
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    categoria: Optional[str] = None,
    metodo: Optional[str] = None,
    pagina: int = 1,
    tamano: int = 10,
) -> dict:
    with obtener_bd() as conn:
        gastos, filtrados = _cargar_y_filtrar(conn, user_id, busqueda, mes, categoria, metodo)
        cats = sqlite_repo.obtener_categorias_usuario(conn, user_id)
    paginado = paginar(filtrados, pagina, tamano)
    return {
        **paginado,
        "total_monto_filtrado": round(sum(g["monto"] for g in filtrados), 2),
        "categorias_disponibles": opciones_unicas(cats, gastos, "categoria"),
        "metodos_disponibles": opciones_unicas(METODOS_GASTO_DEFECTO, gastos, "metodo"),
    }


def obtener_gasto(user_id: str, gasto_id: int) -> dict:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM gastos WHERE id = ? AND usuario_id = ?",
            (gasto_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Gasto no encontrado.")
        return _row_a_gasto(row)


def crear_gasto(
    user_id: str,
    descripcion: str,
    monto: float,
    categoria: str = "Alimentación",
    metodo: str = "Tarjeta",
    fecha: Optional[str] = None,
    notas: str = "",
    comprobante: Optional[str] = None,
) -> dict:
    fecha_norm = _validar_fecha_o_hoy(fecha)
    monto_red = round(float(monto), 2)
    cat_limpia = categoria.strip()

    with obtener_bd() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO categorias (usuario_id, nombre) VALUES (?, ?)",
            (user_id, cat_limpia),
        )
        cur = conn.execute(
            """
            INSERT INTO gastos (usuario_id, fecha, descripcion, categoria, metodo, monto, notas, comprobante)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, fecha_norm, descripcion.strip(), cat_limpia, metodo.strip(), monto_red, notas.strip(), comprobante),
        )
        conn.execute(
            "UPDATE usuarios SET total_gastado = ROUND(total_gastado + ?, 2) WHERE id = ?",
            (monto_red, user_id),
        )
        recalcular_presupuesto_categoria(conn, user_id, cat_limpia, monto_red)

        row = conn.execute("SELECT * FROM gastos WHERE id = ?", (cur.lastrowid,)).fetchone()
        respuesta = _row_a_gasto(row)
        respuesta["alerta_presupuesto"] = evaluar_alerta_presupuesto(conn, user_id, cat_limpia)
        return respuesta


def actualizar_gasto(user_id: str, gasto_id: int, cambios: dict) -> dict:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM gastos WHERE id = ? AND usuario_id = ?",
            (gasto_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Gasto no encontrado.")
        viejo = _row_a_gasto(row)

        nueva_fecha = _validar_fecha_o_hoy(cambios["fecha"]) if cambios.get("fecha") is not None else viejo["fecha"]
        nuevo_monto = round(float(cambios["monto"]), 2) if cambios.get("monto") is not None else viejo["monto"]
        nueva_cat = (cambios.get("categoria") or viejo["categoria"]).strip()
        nueva_desc = (cambios.get("descripcion") or viejo["descripcion"]).strip()
        nuevo_met = (cambios.get("metodo") or viejo["metodo"]).strip()
        nuevas_notas = (cambios["notas"] if cambios.get("notas") is not None else viejo["notas"]).strip()
        nuevo_comp = cambios["comprobante"] if "comprobante" in cambios else viejo["comprobante"]

        conn.execute(
            "UPDATE usuarios SET total_gastado = ROUND(MAX(0.0, total_gastado - ?), 2) WHERE id = ?",
            (viejo["monto"], user_id),
        )
        recalcular_presupuesto_categoria(conn, user_id, viejo["categoria"], -viejo["monto"])

        conn.execute(
            "UPDATE usuarios SET total_gastado = ROUND(total_gastado + ?, 2) WHERE id = ?",
            (nuevo_monto, user_id),
        )
        recalcular_presupuesto_categoria(conn, user_id, nueva_cat, nuevo_monto)

        conn.execute(
            """
            UPDATE gastos
            SET fecha = ?, descripcion = ?, categoria = ?, metodo = ?, monto = ?, notas = ?, comprobante = ?
            WHERE id = ? AND usuario_id = ?
            """,
            (nueva_fecha, nueva_desc, nueva_cat, nuevo_met, nuevo_monto, nuevas_notas, nuevo_comp, gasto_id, user_id),
        )
        actualizado = conn.execute("SELECT * FROM gastos WHERE id = ?", (gasto_id,)).fetchone()
        respuesta = _row_a_gasto(actualizado)
        respuesta["alerta_presupuesto"] = evaluar_alerta_presupuesto(conn, user_id, nueva_cat)
        return respuesta


def eliminar_gasto(user_id: str, gasto_id: int) -> None:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM gastos WHERE id = ? AND usuario_id = ?",
            (gasto_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Gasto no encontrado.")
        viejo = _row_a_gasto(row)
        conn.execute("DELETE FROM gastos WHERE id = ? AND usuario_id = ?", (gasto_id, user_id))
        conn.execute(
            "UPDATE usuarios SET total_gastado = ROUND(MAX(0.0, total_gastado - ?), 2) WHERE id = ?",
            (viejo["monto"], user_id),
        )
        recalcular_presupuesto_categoria(conn, user_id, viejo["categoria"], -viejo["monto"])


def exportar_gastos_csv(
    user_id: str,
    busqueda: Optional[str] = None,
    mes: Optional[str] = None,
    categoria: Optional[str] = None,
    metodo: Optional[str] = None,
) -> str:
    with obtener_bd() as conn:
        _, registros = _cargar_y_filtrar(conn, user_id, busqueda, mes, categoria, metodo)
    filas = [
        [g["id"], g["fecha"], g["descripcion"], g["categoria"], g["metodo"], f"{g['monto']:.2f}", g.get("notas", "")]
        for g in registros
    ]
    return generar_csv(["ID", "Fecha", "Descripción", "Categoría", "Método", "Monto", "Notas"], filas)


def exportar_gastos_pdf(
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
    total_monto = sum(g["monto"] for g in registros)
    return generar_pdf_secciones(
        titulo="CENTS - Historial de Gastos",
        subtitulo="Reporte de movimientos filtrados",
        resumen=[
            ("Movimientos exportados", str(len(registros))),
            ("Total acumulado", f"$ {total_monto:,.2f}"),
        ],
        secciones=[
            {
                "titulo": "Detalle de gastos",
                "columnas": [
                    ("FECHA", 95, "left", 14),
                    ("DESCRIPCIÓN", 275, "left", 46),
                    ("CATEGORÍA", 145, "left", 24),
                    ("MÉTODO", 130, "left", 20),
                    ("MONTO", 125, "right", 18),
                ],
                "filas": [
                    [g["fecha"], g["descripcion"], g["categoria"], g["metodo"], f"$ {g['monto']:,.2f}"]
                    for g in registros
                ],
            }
        ],
        usuario=nombre_u,
    )
