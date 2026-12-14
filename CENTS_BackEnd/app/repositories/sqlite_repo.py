"""
CENTS - Repositorio SQLite.

Proporciona operaciones de acceso y persistencia sobre SQLite para usuarios,
credenciales, preferencias, transacciones, presupuestos e inversiones.
"""

import json
import sqlite3
from datetime import date
from typing import Any, Dict, List, Optional

from app.core.utilidades import calcular_iniciales, formatear_fecha
from app.models.entidades import CATEGORIAS_GASTO_DEFECTO


def serializar_usuario_row(row: sqlite3.Row) -> Dict[str, Any]:
    """Convierte una fila de `usuarios` a diccionario público sin exponer el hash."""
    return {
        "id": row["id"],
        "nombre": row["nombre"],
        "primer_nombre": row["primer_nombre"],
        "apellido": row["apellido"],
        "correo": row["correo"],
        "telefono": row["telefono"],
        "tipo_cuenta": row["tipo_cuenta"],
        "fecha_registro": row["fecha_registro"],
        "moneda": row["moneda"],
        "idioma": row["idioma"],
        "tema": row["tema"],
        "iniciales": row["iniciales"],
        "foto_nombre": row["foto_nombre"],
        "ultima_actualizacion_clave": row["ultima_actualizacion_clave"],
    }


def row_a_presupuesto(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "categoria": row["categoria"],
        "nombre": row["nombre"],
        "periodo": row["periodo"],
        "mes_inicio": row["mes_inicio"],
        "descripcion": row["descripcion"],
        "gastado": round(float(row["gastado"]), 2),
        "limite": round(float(row["limite"]), 2),
        "porcentaje": int(row["porcentaje"]),
        "estado": row["estado"],
        "color": json.loads(row["color_json"]),
    }


def obtener_usuario_por_id(conn: sqlite3.Connection, user_id: str) -> Optional[sqlite3.Row]:
    return conn.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,)).fetchone()


def obtener_usuario_por_correo(conn: sqlite3.Connection, correo: str) -> Optional[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM usuarios WHERE lower(correo) = lower(?)",
        (correo.strip(),),
    ).fetchone()


def obtener_usuario_demo(conn: sqlite3.Connection) -> Optional[sqlite3.Row]:
    demo = obtener_usuario_por_id(conn, "FIN 2026 00128")
    if demo is not None:
        return demo
    return conn.execute("SELECT * FROM usuarios ORDER BY rowid ASC LIMIT 1").fetchone()


def crear_usuario(
    conn: sqlite3.Connection,
    nombre_completo: str,
    correo: str,
    contrasena_hash: str,
) -> sqlite3.Row:
    conteo = conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
    uid = f"FIN 2026 {128 + conteo:05d}"
    while obtener_usuario_por_id(conn, uid) is not None:
        conteo += 1
        uid = f"FIN 2026 {128 + conteo:05d}"

    partes = nombre_completo.strip().split(" ", 1)
    primer_nombre = partes[0]
    apellido = partes[1] if len(partes) > 1 else ""
    iniciales = calcular_iniciales(primer_nombre, apellido)
    fecha_reg = formatear_fecha(date.today())

    conn.execute(
        """
        INSERT INTO usuarios (
            id, nombre, primer_nombre, apellido, correo, contrasena_hash,
            fecha_registro, iniciales, ultima_actualizacion_clave
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            uid,
            nombre_completo.strip(),
            primer_nombre,
            apellido,
            correo.strip().lower(),
            contrasena_hash,
            fecha_reg,
            iniciales,
            "hoy",
        ),
    )
    conn.execute("INSERT INTO configuraciones_notificacion (usuario_id) VALUES (?)", (uid,))
    conn.execute("INSERT INTO configuraciones_seguridad (usuario_id) VALUES (?)", (uid,))
    conn.executemany(
        "INSERT INTO categorias (usuario_id, nombre) VALUES (?, ?)",
        [(uid, c) for c in CATEGORIAS_GASTO_DEFECTO],
    )
    return obtener_usuario_por_id(conn, uid)  # type: ignore[return-value]


def token_esta_revocado(conn: sqlite3.Connection, token: str) -> bool:
    row = conn.execute("SELECT 1 FROM tokens_revocados WHERE token = ?", (token,)).fetchone()
    return row is not None


def revocar_token(conn: sqlite3.Connection, token: str) -> None:
    conn.execute("INSERT OR IGNORE INTO tokens_revocados (token) VALUES (?)", (token,))


def obtener_notificaciones(conn: sqlite3.Connection, user_id: str) -> Dict[str, bool]:
    row = conn.execute(
        "SELECT general, presupuesto, pagos, resumen, consejos, novedades FROM configuraciones_notificacion WHERE usuario_id = ?",
        (user_id,),
    ).fetchone()
    if row is None:
        return {"general": True, "presupuesto": True, "pagos": True, "resumen": False, "consejos": True, "novedades": False}
    return {k: bool(row[k]) for k in row.keys()}


def obtener_seguridad(conn: sqlite3.Connection, user_id: str) -> Dict[str, bool]:
    row = conn.execute(
        "SELECT dos_pasos, alertas_acceso FROM configuraciones_seguridad WHERE usuario_id = ?",
        (user_id,),
    ).fetchone()
    if row is None:
        return {"dos_pasos": False, "alertas_acceso": True}
    return {k: bool(row[k]) for k in row.keys()}


def obtener_categorias_usuario(conn: sqlite3.Connection, user_id: str) -> List[str]:
    rows = conn.execute(
        "SELECT nombre FROM categorias WHERE usuario_id = ? ORDER BY id ASC",
        (user_id,),
    ).fetchall()
    return [r["nombre"] for r in rows]
