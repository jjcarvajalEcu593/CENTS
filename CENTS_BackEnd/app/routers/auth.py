"""Blueprint de autenticación (login, registro, recuperación y cambio de contraseña)."""

from flask import Blueprint, jsonify

from app.core.dependencias import obtener_token_actual, obtener_usuario_actual_id
from app.core.errores import obtener_json_cuerpo, texto_requerido
from app.services import auth_service

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.post("/login")
def login():
    datos = obtener_json_cuerpo()
    correo = texto_requerido(datos, "correo", "correo", min_len=3, max_len=120)
    contrasena = texto_requerido(datos, "contrasena", "contrasena", min_len=1, max_len=200)
    return jsonify(auth_service.iniciar_sesion(correo, contrasena)), 200


@bp.post("/registro")
def registro():
    datos = obtener_json_cuerpo()
    nombre = texto_requerido(datos, "nombre_completo", "nombre_completo", min_len=2, max_len=120)
    correo = texto_requerido(datos, "correo", "correo", min_len=3, max_len=120)
    contrasena = texto_requerido(datos, "contrasena", "contrasena", min_len=8, max_len=200)
    confirmar = texto_requerido(datos, "confirmar_contrasena", "confirmar_contrasena", min_len=8, max_len=200)
    acepta = bool(datos.get("acepta_terminos", True))
    return jsonify(auth_service.registrar_usuario(nombre, correo, contrasena, confirmar, acepta)), 201


@bp.post("/recuperar-contrasena")
def recuperar_contrasena():
    datos = obtener_json_cuerpo()
    correo = texto_requerido(datos, "correo", "correo", min_len=3, max_len=120)
    return jsonify(auth_service.solicitar_recuperacion(correo)), 200


@bp.post("/cambiar-contrasena")
def cambiar_contrasena():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    actual = texto_requerido(datos, "contrasena_actual", "contrasena_actual", min_len=1, max_len=200)
    nueva = texto_requerido(datos, "nueva_contrasena", "nueva_contrasena", min_len=8, max_len=200)
    confirmar = texto_requerido(datos, "confirmar_contrasena", "confirmar_contrasena", min_len=8, max_len=200)
    return jsonify(auth_service.cambiar_contrasena(user_id, actual, nueva, confirmar)), 200


@bp.post("/logout")
def logout():
    token = obtener_token_actual() or ""
    return jsonify(auth_service.cerrar_sesion(token)), 200
