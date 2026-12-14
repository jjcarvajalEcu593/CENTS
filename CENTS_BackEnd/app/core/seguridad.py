"""
CENTS - Utilidades de seguridad (hashing de contraseñas y tokens firmados).

Implementado exclusivamente con la librería estándar de Python para evitar
dependencias nativas frágiles entre versiones de Python.
"""

import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from typing import Optional

from app.core.config import config


def hashear_contrasena(contrasena: str) -> str:
    """Genera un hash PBKDF2-HMAC-SHA256 con salt aleatorio."""
    salt = secrets.token_hex(16)
    derivado = hashlib.pbkdf2_hmac(
        "sha256",
        contrasena.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    )
    return f"pbkdf2_sha256${salt}${derivado.hex()}"


def verificar_contrasena(contrasena_plana: str, hash_almacenado: str) -> bool:
    """Verifica en tiempo constante si la contraseña coincide con el hash."""
    try:
        algoritmo, salt, hex_esperado = hash_almacenado.split("$", 2)
        if algoritmo != "pbkdf2_sha256":
            return False
        derivado = hashlib.pbkdf2_hmac(
            "sha256",
            contrasena_plana.encode("utf-8"),
            salt.encode("utf-8"),
            120_000,
        )
        return hmac.compare_digest(derivado.hex(), hex_esperado)
    except ValueError:
        return False


def validar_fortaleza_contrasena(contrasena: str) -> Optional[str]:
    """
    Valida las reglas de contraseña de la vista Cambiar Contraseña:
    mínimo 8 caracteres, incluyendo al menos una letra y un número.
    Devuelve el mensaje de error o None si es válida.
    """
    if len(contrasena) < 8:
        return "La contraseña debe tener al menos 8 caracteres."
    if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]", contrasena):
        return "La contraseña debe incluir al menos una letra."
    if not re.search(r"\d", contrasena):
        return "La contraseña debe incluir al menos un número."
    return None


def _b64_encode(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def _b64_decode(texto: str) -> bytes:
    relleno = "=" * (-len(texto) % 4)
    return base64.urlsafe_b64decode(texto + relleno)


def crear_token_acceso(user_id: str, correo: str) -> str:
    """Crea un token firmado con HMAC-SHA256."""
    ahora = int(time.time())
    payload = {
        "sub": user_id,
        "correo": correo,
        "iat": ahora,
        "exp": ahora + config.duracion_token_segundos,
        "jti": secrets.token_hex(8),
    }
    cuerpo = _b64_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    firma = hmac.new(
        config.secreto_tokens.encode("utf-8"),
        cuerpo.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{cuerpo}.{_b64_encode(firma)}"


def decodificar_token_acceso(token: str) -> Optional[dict]:
    """Valida firma y expiración de un token; devuelve el payload o None."""
    try:
        cuerpo, firma_b64 = token.split(".", 1)
        firma_esperada = hmac.new(
            config.secreto_tokens.encode("utf-8"),
            cuerpo.encode("ascii"),
            hashlib.sha256,
        ).digest()
        firma_recibida = _b64_decode(firma_b64)
        if not hmac.compare_digest(firma_esperada, firma_recibida):
            return None
        payload = json.loads(_b64_decode(cuerpo).decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            return None
        return payload
    except Exception:
        return None
