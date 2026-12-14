"""Servicio de autenticación con persistencia de credenciales en SQLite."""

from app.core.errores import ErrorAPI
from app.core.seguridad import (
    crear_token_acceso,
    hashear_contrasena,
    validar_fortaleza_contrasena,
    verificar_contrasena,
)
from app.database import obtener_bd
from app.repositories import sqlite_repo


def iniciar_sesion(correo: str, contrasena: str) -> dict:
    with obtener_bd() as conn:
        usuario = sqlite_repo.obtener_usuario_por_correo(conn, correo)
        if usuario is None or not verificar_contrasena(contrasena, usuario["contrasena_hash"]):
            raise ErrorAPI(401, "Correo electrónico o contraseña incorrectos.")
        seguridad = sqlite_repo.obtener_seguridad(conn, usuario["id"])
        token = crear_token_acceso(usuario["id"], usuario["correo"])
        return {
            "access_token": token,
            "token_type": "bearer",
            "requiere_dos_pasos": seguridad.get("dos_pasos", False),
            "usuario": sqlite_repo.serializar_usuario_row(usuario),
        }


def registrar_usuario(
    nombre_completo: str,
    correo: str,
    contrasena: str,
    confirmar_contrasena: str,
    acepta_terminos: bool = True,
) -> dict:
    if not acepta_terminos:
        raise ErrorAPI(400, "Debes aceptar los términos y condiciones para crear una cuenta.")
    if contrasena != confirmar_contrasena:
        raise ErrorAPI(400, "Las contraseñas no coinciden.")
    error_clave = validar_fortaleza_contrasena(contrasena)
    if error_clave:
        raise ErrorAPI(400, error_clave)

    with obtener_bd() as conn:
        if sqlite_repo.obtener_usuario_por_correo(conn, correo) is not None:
            raise ErrorAPI(409, "Ya existe una cuenta registrada con ese correo electrónico.")
        usuario = sqlite_repo.crear_usuario(
            conn,
            nombre_completo=nombre_completo,
            correo=correo,
            contrasena_hash=hashear_contrasena(contrasena),
        )
        token = crear_token_acceso(usuario["id"], usuario["correo"])
        return {
            "access_token": token,
            "token_type": "bearer",
            "requiere_dos_pasos": False,
            "usuario": sqlite_repo.serializar_usuario_row(usuario),
        }


def solicitar_recuperacion(correo: str) -> dict:
    return {
        "mensaje": "Si el correo está registrado, recibirás un enlace para restablecer tu contraseña.",
        "detalle": f"Revisa también tu carpeta de correo no deseado ({correo.strip()}).",
    }


def cambiar_contrasena(
    user_id: str,
    contrasena_actual: str,
    nueva_contrasena: str,
    confirmar_contrasena: str,
) -> dict:
    with obtener_bd() as conn:
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")
        if not verificar_contrasena(contrasena_actual, usuario["contrasena_hash"]):
            raise ErrorAPI(400, "La contraseña actual no es correcta.")
        if nueva_contrasena != confirmar_contrasena:
            raise ErrorAPI(400, "La nueva contraseña y su confirmación no coinciden.")
        error_clave = validar_fortaleza_contrasena(nueva_contrasena)
        if error_clave:
            raise ErrorAPI(400, error_clave)

        conn.execute(
            "UPDATE usuarios SET contrasena_hash = ?, ultima_actualizacion_clave = 'hoy' WHERE id = ?",
            (hashear_contrasena(nueva_contrasena), user_id),
        )
    return {"mensaje": "Contraseña actualizada correctamente."}


def cerrar_sesion(token: str) -> dict:
    if token:
        with obtener_bd() as conn:
            sqlite_repo.revocar_token(conn, token)
    return {"mensaje": "Sesión cerrada correctamente."}
