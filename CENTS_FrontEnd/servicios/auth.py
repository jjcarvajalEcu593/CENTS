"""
CENTS - Autenticación
Sin CENTS_API_URL funciona en modo demostración (acepta cualquier dato válido).
Con la URL definida llama al backend Flask:
    POST /auth/login                {correo, contrasena}                                -> {access_token, usuario}
    POST /auth/registro             {nombre_completo, correo, contrasena, confirmar_contrasena, acepta_terminos}
    POST /auth/recuperar-contrasena {correo}                                            -> {mensaje, detalle}
    POST /auth/cambiar-contrasena   {contrasena_actual, nueva_contrasena, confirmar_contrasena}
    POST /auth/logout               {}
"""
import time

from servicios.config import usa_api
from servicios.api_cliente import api, ErrorServicio


def iniciar_sesion(correo, clave):
    if usa_api():
        datos = api.post("/auth/login", {"correo": correo.strip(), "contrasena": clave}) or {}
        token = datos.get("access_token") or datos.get("token")
        api.token = token
        return {
            "token": token,
            "access_token": token,
            "usuario": datos.get("usuario") or {},
            "requiere_dos_pasos": bool(datos.get("requiere_dos_pasos", False)),
        }
    time.sleep(0.3)
    return {"token": "token-demo", "access_token": "token-demo", "usuario": {"correo": correo.strip()}}


def registrar(nombre, correo, clave, confirmar_clave=None, acepta_terminos=True):
    if usa_api():
        datos = api.post(
            "/auth/registro",
            {
                "nombre_completo": nombre.strip(),
                "correo": correo.strip(),
                "contrasena": clave,
                "confirmar_contrasena": confirmar_clave if confirmar_clave is not None else clave,
                "acepta_terminos": bool(acepta_terminos),
            },
        ) or {}
        token = datos.get("access_token") or datos.get("token")
        api.token = token
        return {
            "token": token,
            "access_token": token,
            "usuario": datos.get("usuario") or {},
        }
    time.sleep(0.3)
    return {
        "token": "token-demo",
        "access_token": "token-demo",
        "usuario": {"nombre": nombre.strip(), "correo": correo.strip()},
    }


def recuperar(correo):
    if usa_api():
        return api.post("/auth/recuperar-contrasena", {"correo": correo.strip()})
    time.sleep(0.3)
    return {"mensaje": "Solicitud registrada."}


def cambiar_contrasena(contrasena_actual, nueva_contrasena, confirmar_contrasena):
    if usa_api():
        return api.post(
            "/auth/cambiar-contrasena",
            {
                "contrasena_actual": contrasena_actual,
                "nueva_contrasena": nueva_contrasena,
                "confirmar_contrasena": confirmar_contrasena,
            },
        )
    return {"mensaje": "Contraseña actualizada."}


def cerrar_sesion():
    if usa_api() and api.token:
        try:
            api.post("/auth/logout")
        except ErrorServicio:
            pass
    api.token = None
