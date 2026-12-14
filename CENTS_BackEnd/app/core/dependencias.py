"""Dependencias de autenticación para rutas Flask usando SQLite."""

from typing import Optional
from flask import request

from app.core.config import config
from app.core.errores import ErrorAPI
from app.core.seguridad import decodificar_token_acceso
from app.database import obtener_bd
from app.repositories import sqlite_repo


def obtener_token_actual() -> Optional[str]:
    cabecera = request.headers.get("Authorization", "")
    if cabecera.lower().startswith("bearer "):
        token = cabecera[7:].strip()
        return token or None
    return None


def obtener_usuario_actual_id() -> str:
    """
    Resuelve el `user_id` autenticado a partir del token Bearer.
    Si no hay token y `permitir_modo_demo_sin_token` está activo, usa el usuario demo.
    """
    token = obtener_token_actual()
    with obtener_bd() as conn:
        if not token:
            if config.permitir_modo_demo_sin_token:
                demo = sqlite_repo.obtener_usuario_demo(conn)
                if demo is not None:
                    return demo["id"]
            raise ErrorAPI(401, "Autenticación requerida.")

        if sqlite_repo.token_esta_revocado(conn, token):
            raise ErrorAPI(401, "La sesión ha sido cerrada. Inicia sesión nuevamente.")

        payload = decodificar_token_acceso(token)
        if payload is None:
            raise ErrorAPI(401, "Token inválido o expirado.")

        usuario = sqlite_repo.obtener_usuario_por_id(conn, payload.get("sub", ""))
        if usuario is None:
            raise ErrorAPI(401, "Usuario asociado al token no encontrado.")
        return usuario["id"]
