"""Servicio de perfil de usuario sobre SQLite."""

from typing import Optional

from app.core.errores import ErrorAPI
from app.core.utilidades import calcular_iniciales
from app.database import obtener_bd
from app.repositories import sqlite_repo


def obtener_perfil(user_id: str) -> dict:
    with obtener_bd() as conn:
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")
        return sqlite_repo.serializar_usuario_row(usuario)


def actualizar_perfil(
    user_id: str,
    primer_nombre: Optional[str] = None,
    apellido: Optional[str] = None,
    nombre: Optional[str] = None,
    correo: Optional[str] = None,
    telefono: Optional[str] = None,
) -> dict:
    with obtener_bd() as conn:
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")

        nuevo_correo = usuario["correo"]
        if correo is not None:
            nuevo_correo = correo.strip().lower()
            existente = sqlite_repo.obtener_usuario_por_correo(conn, nuevo_correo)
            if existente is not None and existente["id"] != user_id:
                raise ErrorAPI(409, "Ese correo electrónico ya pertenece a otra cuenta.")

        nuevo_primer = primer_nombre.strip() if primer_nombre is not None else usuario["primer_nombre"]
        nuevo_apellido = apellido.strip() if apellido is not None else usuario["apellido"]

        if nombre is not None:
            nuevo_nombre = nombre.strip()
            if primer_nombre is None and apellido is None:
                partes = nuevo_nombre.split(" ", 1)
                nuevo_primer = partes[0]
                nuevo_apellido = partes[1] if len(partes) > 1 else ""
        elif primer_nombre is not None or apellido is not None:
            nuevo_nombre = f"{nuevo_primer} {nuevo_apellido}".strip()
        else:
            nuevo_nombre = usuario["nombre"]

        nuevo_tel = telefono.strip() if telefono is not None else usuario["telefono"]
        iniciales = calcular_iniciales(nuevo_primer, nuevo_apellido)

        conn.execute(
            """
            UPDATE usuarios
            SET nombre = ?, primer_nombre = ?, apellido = ?, correo = ?, telefono = ?, iniciales = ?
            WHERE id = ?
            """,
            (nuevo_nombre, nuevo_primer, nuevo_apellido, nuevo_correo, nuevo_tel, iniciales, user_id),
        )
        actualizado = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        return sqlite_repo.serializar_usuario_row(actualizado)  # type: ignore[arg-type]


def registrar_foto_perfil(user_id: str, nombre_archivo: str, tamano_bytes: int) -> dict:
    extension = nombre_archivo.rsplit(".", 1)[-1].lower() if "." in nombre_archivo else ""
    if extension not in {"png", "jpg", "jpeg", "webp", "bmp"}:
        raise ErrorAPI(400, "Formato de imagen no válido. Usa PNG, JPG, WEBP o BMP.")
    if tamano_bytes > 5 * 1024 * 1024:
        raise ErrorAPI(400, "La fotografía supera el límite máximo de 5 MB.")

    with obtener_bd() as conn:
        conn.execute(
            "UPDATE usuarios SET foto_nombre = ? WHERE id = ?",
            (nombre_archivo, user_id),
        )
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")
        return sqlite_repo.serializar_usuario_row(usuario)
