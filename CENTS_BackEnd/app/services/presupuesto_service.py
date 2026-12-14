"""Servicio de presupuestos, alertas y categorías sobre SQLite."""

import json
import sqlite3
from typing import List, Optional

from app.core.errores import ErrorAPI
from app.database import obtener_bd
from app.models.entidades import (
    CATEGORIAS_INGRESO_DEFECTO,
    METODOS_GASTO_DEFECTO,
    METODOS_INGRESO_DEFECTO,
)
from app.repositories import sqlite_repo


def _estado_y_color(porcentaje: int):
    if porcentaje > 100:
        return "¡Presupuesto excedido!", [0.937, 0.267, 0.267, 1]
    if porcentaje >= 85:
        return "Cerca del límite", [0.96, 0.62, 0.04, 1]
    return "Dentro del presupuesto", [0.086, 0.686, 0.38, 1]


def recalcular_presupuesto_categoria(
    conn: sqlite3.Connection,
    user_id: str,
    categoria: str,
    delta_monto: float,
) -> None:
    rows = conn.execute(
        "SELECT * FROM presupuestos WHERE usuario_id = ? AND lower(categoria) = lower(?)",
        (user_id, categoria.strip()),
    ).fetchall()
    for r in rows:
        gastado = round(max(0.0, float(r["gastado"]) + delta_monto), 2)
        limite = float(r["limite"])
        pct = int((gastado / limite) * 100) if limite > 0 else 0
        estado, color = _estado_y_color(pct)
        conn.execute(
            """
            UPDATE presupuestos
            SET gastado = ?, porcentaje = ?, estado = ?, color_json = ?
            WHERE id = ? AND usuario_id = ?
            """,
            (gastado, pct, estado, json.dumps(color), r["id"], user_id),
        )


def evaluar_alerta_presupuesto(conn: sqlite3.Connection, user_id: str, categoria: str) -> Optional[dict]:
    notif = sqlite_repo.obtener_notificaciones(conn, user_id)
    if not (notif.get("general", True) and notif.get("presupuesto", True)):
        return None

    row = conn.execute(
        "SELECT * FROM presupuestos WHERE usuario_id = ? AND lower(categoria) = lower(?) LIMIT 1",
        (user_id, categoria.strip()),
    ).fetchone()
    if row is None or int(row["porcentaje"]) < 85:
        return None

    pct = int(row["porcentaje"])
    gastado = round(float(row["gastado"]), 2)
    limite = round(float(row["limite"]), 2)
    cat = row["categoria"]
    if pct > 100:
        excedente = round(gastado - limite, 2)
        return {
            "nivel": "peligro",
            "categoria": cat,
            "gastado": gastado,
            "limite": limite,
            "porcentaje": pct,
            "excedente": excedente,
            "restante": 0.0,
            "titulo": f"¡Presupuesto excedido en {cat}!",
            "mensaje": f"Llevas ${gastado:,.2f} de ${limite:,.2f} ({pct}%), superando tu límite por ${excedente:,.2f}.",
            "consejo": f"Consejo: Pausa gastos no esenciales en «{cat}» el resto del mes o ajusta tu límite desde Presupuestos.",
        }

    restante = round(max(0.0, limite - gastado), 2)
    return {
        "nivel": "advertencia",
        "categoria": cat,
        "gastado": gastado,
        "limite": limite,
        "porcentaje": pct,
        "excedente": 0.0,
        "restante": restante,
        "titulo": f"Cerca del límite en {cat}",
        "mensaje": f"Ya utilizaste el {pct}% de tu presupuesto (${gastado:,.2f} de ${limite:,.2f}). Te quedan ${restante:,.2f}.",
        "consejo": f"Consejo: Prioriza solo consumos necesarios en «{cat}» para cerrar el mes sin exceder tu meta.",
    }


def obtener_alertas_presupuesto(user_id: str) -> List[dict]:
    with obtener_bd() as conn:
        rows = conn.execute(
            "SELECT categoria FROM presupuestos WHERE usuario_id = ? AND porcentaje >= 85 ORDER BY porcentaje DESC",
            (user_id,),
        ).fetchall()
        alertas = []
        for r in rows:
            alerta = evaluar_alerta_presupuesto(conn, user_id, r["categoria"])
            if alerta:
                alertas.append(alerta)
        return alertas


def obtener_resumen_presupuestos(user_id: str, categoria: Optional[str] = None) -> dict:
    with obtener_bd() as conn:
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")

        if categoria:
            rows = conn.execute(
                "SELECT * FROM presupuestos WHERE usuario_id = ? AND lower(categoria) = lower(?) ORDER BY id ASC",
                (user_id, categoria.strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM presupuestos WHERE usuario_id = ? ORDER BY id ASC",
                (user_id,),
            ).fetchall()

        total = round(float(usuario["presupuesto_total"]), 2)
        gastado = round(float(usuario["total_gastado"]), 2)
        disponible = round(total - gastado, 2)
        pct = int((gastado / total) * 100) if total > 0 else 0
        return {
            "presupuesto_total": total,
            "total_gastado": gastado,
            "disponible": disponible,
            "porcentaje_utilizado": pct,
            "presupuestos": [sqlite_repo.row_a_presupuesto(r) for r in rows],
            "categorias": sqlite_repo.obtener_categorias_usuario(conn, user_id),
        }


def _crear_presupuesto_en_conn(
    conn: sqlite3.Connection,
    user_id: str,
    nombre: str,
    categoria: str,
    limite: float,
    periodo: str = "Mensual",
    mes_inicio: str = "Noviembre 2026",
    descripcion: str = "",
) -> dict:
    cat_limpia = (categoria or nombre).strip()
    conn.execute(
        "INSERT OR IGNORE INTO categorias (usuario_id, nombre) VALUES (?, ?)",
        (user_id, cat_limpia),
    )
    color = [0.086, 0.686, 0.38, 1]
    lim = round(float(limite), 2)
    cur = conn.execute(
        """
        INSERT INTO presupuestos (
            usuario_id, categoria, nombre, periodo, mes_inicio, descripcion,
            gastado, limite, porcentaje, estado, color_json
        ) VALUES (?, ?, ?, ?, ?, ?, 0.0, ?, 0, 'Dentro del presupuesto', ?)
        """,
        (user_id, cat_limpia, nombre.strip(), periodo.strip(), mes_inicio.strip(), descripcion.strip(), lim, json.dumps(color)),
    )
    conn.execute(
        "UPDATE usuarios SET presupuesto_total = ROUND(presupuesto_total + ?, 2) WHERE id = ?",
        (lim, user_id),
    )
    row = conn.execute("SELECT * FROM presupuestos WHERE id = ?", (cur.lastrowid,)).fetchone()
    return sqlite_repo.row_a_presupuesto(row)  # type: ignore[arg-type]


def crear_presupuesto(
    user_id: str,
    nombre: str,
    categoria: str,
    limite: float,
    periodo: str = "Mensual",
    mes_inicio: str = "Noviembre 2026",
    descripcion: str = "",
) -> dict:
    with obtener_bd() as conn:
        return _crear_presupuesto_en_conn(conn, user_id, nombre, categoria, limite, periodo, mes_inicio, descripcion)


def actualizar_presupuesto(user_id: str, presupuesto_id: int, cambios: dict) -> dict:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT * FROM presupuestos WHERE id = ? AND usuario_id = ?",
            (presupuesto_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Presupuesto no encontrado.")

        limite_anterior = float(row["limite"])
        nuevo_limite = round(float(cambios["limite"]), 2) if "limite" in cambios and cambios["limite"] is not None else limite_anterior
        gastado = float(row["gastado"])
        pct = int((gastado / nuevo_limite) * 100) if nuevo_limite > 0 else 0
        estado, color = _estado_y_color(pct)

        categoria = (cambios.get("categoria") or row["categoria"]).strip()
        nombre = (cambios.get("nombre") or row["nombre"]).strip()
        periodo = (cambios.get("periodo") or row["periodo"]).strip()
        mes_inicio = (cambios.get("mes_inicio") or row["mes_inicio"]).strip()
        descripcion = (cambios.get("descripcion") if cambios.get("descripcion") is not None else row["descripcion"]).strip()

        conn.execute(
            """
            UPDATE presupuestos
            SET categoria = ?, nombre = ?, periodo = ?, mes_inicio = ?, descripcion = ?,
                limite = ?, porcentaje = ?, estado = ?, color_json = ?
            WHERE id = ? AND usuario_id = ?
            """,
            (categoria, nombre, periodo, mes_inicio, descripcion, nuevo_limite, pct, estado, json.dumps(color), presupuesto_id, user_id),
        )
        if nuevo_limite != limite_anterior:
            conn.execute(
                "UPDATE usuarios SET presupuesto_total = ROUND(MAX(0.0, presupuesto_total - ? + ?), 2) WHERE id = ?",
                (limite_anterior, nuevo_limite, user_id),
            )

        actualizado = conn.execute("SELECT * FROM presupuestos WHERE id = ?", (presupuesto_id,)).fetchone()
        res = sqlite_repo.row_a_presupuesto(actualizado)  # type: ignore[arg-type]
        res["alerta_presupuesto"] = evaluar_alerta_presupuesto(conn, user_id, categoria)
        return res


def eliminar_presupuesto(user_id: str, presupuesto_id: int) -> None:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT limite FROM presupuestos WHERE id = ? AND usuario_id = ?",
            (presupuesto_id, user_id),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Presupuesto no encontrado.")
        conn.execute("DELETE FROM presupuestos WHERE id = ? AND usuario_id = ?", (presupuesto_id, user_id))
        conn.execute(
            "UPDATE usuarios SET presupuesto_total = ROUND(MAX(0.0, presupuesto_total - ?), 2) WHERE id = ?",
            (float(row["limite"]), user_id),
        )


def listar_categorias(user_id: str) -> dict:
    with obtener_bd() as conn:
        return {
            "categorias_gasto": sqlite_repo.obtener_categorias_usuario(conn, user_id),
            "categorias_ingreso": list(CATEGORIAS_INGRESO_DEFECTO),
            "metodos_gasto": list(METODOS_GASTO_DEFECTO),
            "metodos_ingreso": list(METODOS_INGRESO_DEFECTO),
        }


def crear_categoria(user_id: str, nombre: str, limite: float = 0.0) -> dict:
    limpio = nombre.strip()
    with obtener_bd() as conn:
        existe = conn.execute(
            "SELECT 1 FROM categorias WHERE usuario_id = ? AND lower(nombre) = lower(?)",
            (user_id, limpio),
        ).fetchone()
        if existe is not None:
            raise ErrorAPI(409, "Ya existe una categoría con ese nombre.")
        conn.execute(
            "INSERT INTO categorias (usuario_id, nombre) VALUES (?, ?)",
            (user_id, limpio),
        )
        presupuesto_creado = None
        if limite and limite > 0:
            presupuesto_creado = _crear_presupuesto_en_conn(conn, user_id, limpio, limpio, limite)
        return {
            "categoria": limpio,
            "presupuesto": presupuesto_creado,
            "categorias": sqlite_repo.obtener_categorias_usuario(conn, user_id),
        }


def eliminar_categoria(user_id: str, nombre: str) -> dict:
    with obtener_bd() as conn:
        row = conn.execute(
            "SELECT id, nombre FROM categorias WHERE usuario_id = ? AND lower(nombre) = lower(?)",
            (user_id, nombre.strip()),
        ).fetchone()
        if row is None:
            raise ErrorAPI(404, "Categoría no encontrada.")
        conn.execute("DELETE FROM categorias WHERE id = ?", (row["id"],))
        return {
            "mensaje": f"Categoría '{row['nombre']}' eliminada.",
            "categorias": sqlite_repo.obtener_categorias_usuario(conn, user_id),
        }
