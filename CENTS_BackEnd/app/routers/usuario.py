"""Blueprint del perfil de usuario."""

from flask import Blueprint, jsonify, request

from app.core.dependencias import obtener_usuario_actual_id
from app.core.errores import ErrorAPI, obtener_json_cuerpo, texto_requerido
from app.services import usuario_service

bp = Blueprint("usuario", __name__, url_prefix="/usuario")


@bp.get("/perfil")
def obtener_perfil():
    user_id = obtener_usuario_actual_id()
    return jsonify(usuario_service.obtener_perfil(user_id)), 200


@bp.put("/perfil")
def actualizar_perfil():
    user_id = obtener_usuario_actual_id()
    datos = obtener_json_cuerpo()
    return jsonify(
        usuario_service.actualizar_perfil(
            user_id,
            primer_nombre=texto_requerido(datos, "primer_nombre", "primer_nombre", 1, 60)
            if datos.get("primer_nombre") is not None else None,
            apellido=str(datos["apellido"]) if datos.get("apellido") is not None else None,
            nombre=texto_requerido(datos, "nombre", "nombre", 1, 120)
            if datos.get("nombre") is not None else None,
            correo=texto_requerido(datos, "correo", "correo", 3, 120)
            if datos.get("correo") is not None else None,
            telefono=texto_requerido(datos, "telefono", "telefono", 5, 30)
            if datos.get("telefono") is not None else None,
        )
    ), 200


@bp.post("/foto")
def subir_foto():
    user_id = obtener_usuario_actual_id()
    archivo = request.files.get("archivo")
    if archivo is None or not archivo.filename:
        raise ErrorAPI(400, "Debes enviar un archivo de imagen en el campo 'archivo'.")
    contenido = archivo.read()
    return jsonify(
        usuario_service.registrar_foto_perfil(
            user_id,
            nombre_archivo=archivo.filename,
            tamano_bytes=len(contenido),
        )
    ), 200
