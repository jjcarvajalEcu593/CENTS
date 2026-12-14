"""Servicio de configuración: preferencias, notificaciones, seguridad y privacidad."""

from typing import Optional

from app.core.errores import ErrorAPI
from app.database import obtener_bd
from app.models.entidades import IDIOMAS_SOPORTADOS, MONEDAS_SOPORTADAS, TEMAS_SOPORTADOS
from app.repositories import sqlite_repo

TERMINOS_CONDICIONES = [
    {"titulo": "1. Aceptación de los términos", "contenido": "Al crear una cuenta o utilizar CENTS, el usuario declara haber leído, comprendido y aceptado los presentes Términos y Condiciones. Si no está de acuerdo con alguna de sus disposiciones, deberá abstenerse de utilizar la aplicación."},
    {"titulo": "2. Descripción del servicio", "contenido": "CENTS es una herramienta de gestión financiera personal que permite registrar ingresos, gastos, presupuestos e inversiones con fines informativos y organizativos. La aplicación no constituye asesoría financiera, contable, legal ni tributaria."},
    {"titulo": "3. Registro y seguridad de la cuenta", "contenido": "El usuario es responsable de la veracidad de los datos proporcionados y de mantener la confidencialidad de sus credenciales de acceso. Cualquier actividad realizada desde su cuenta se presumirá efectuada por el propio usuario."},
    {"titulo": "4. Uso adecuado", "contenido": "El usuario se compromete a utilizar la aplicación de forma lícita y a no intentar vulnerar su seguridad, alterar su funcionamiento ni acceder a información de terceros."},
    {"titulo": "5. Propiedad intelectual", "contenido": "El software, el diseño, las marcas y los contenidos de CENTS pertenecen a sus titulares y se encuentran protegidos por la normativa aplicable. Se concede al usuario una licencia limitada, personal, revocable y no exclusiva para su uso."},
    {"titulo": "6. Limitación de responsabilidad", "contenido": "CENTS se ofrece «tal cual», sin garantía de disponibilidad ininterrumpida. Sus titulares no serán responsables por las decisiones financieras adoptadas con base en la información registrada ni por las pérdidas derivadas del uso de la aplicación."},
    {"titulo": "7. Modificaciones", "contenido": "Los presentes términos podrán ser actualizados en cualquier momento. El uso continuado de la aplicación tras la publicación de los cambios implicará su aceptación."},
    {"titulo": "8. Legislación aplicable", "contenido": "Estos términos se rigen por la legislación vigente del país del titular del servicio y cualquier controversia se someterá a los tribunales competentes."},
]

POLITICA_PRIVACIDAD = [
    {"titulo": "Datos que recopilamos", "contenido": "CENTS trata los datos que el usuario registra voluntariamente: información de perfil, ingresos, gastos, presupuestos e inversiones, así como las preferencias de configuración de la aplicación."},
    {"titulo": "Finalidad del tratamiento", "contenido": "Los datos se utilizan exclusivamente para prestar las funciones de la aplicación, personalizar la experiencia del usuario y mejorar el servicio. No se comercializan ni se ceden a terceros sin consentimiento previo."},
    {"titulo": "Conservación y seguridad", "contenido": "La información se conserva durante el tiempo que la cuenta permanezca activa y se protege mediante medidas técnicas y organizativas razonables para evitar accesos no autorizados, pérdida o alteración."},
    {"titulo": "Derechos del usuario", "contenido": "El usuario puede solicitar el acceso, la rectificación o la eliminación de sus datos personales, así como oponerse a su tratamiento, conforme a la normativa de protección de datos aplicable."},
    {"titulo": "Contacto", "contenido": "Para cualquier consulta sobre privacidad, el usuario podrá comunicarse con el equipo de CENTS a través de los canales de soporte de la aplicación."},
]


def _armar_configuracion(conn, user_id: str) -> dict:
    usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
    if usuario is None:
        raise ErrorAPI(404, "Usuario no encontrado.")
    return {
        "moneda": usuario["moneda"],
        "idioma": usuario["idioma"],
        "tema": usuario["tema"],
        "notificaciones": sqlite_repo.obtener_notificaciones(conn, user_id),
        "seguridad": sqlite_repo.obtener_seguridad(conn, user_id),
    }


def obtener_configuracion(user_id: str) -> dict:
    with obtener_bd() as conn:
        return _armar_configuracion(conn, user_id)


def actualizar_preferencias(
    user_id: str,
    moneda: Optional[str] = None,
    idioma: Optional[str] = None,
    tema: Optional[str] = None,
) -> dict:
    if moneda is not None and moneda not in MONEDAS_SOPORTADAS:
        raise ErrorAPI(422, f"Moneda no soportada. Opciones: {', '.join(MONEDAS_SOPORTADAS)}.")
    if idioma is not None and idioma not in IDIOMAS_SOPORTADOS:
        raise ErrorAPI(422, f"Idioma no soportado. Opciones: {', '.join(IDIOMAS_SOPORTADOS)}.")
    if tema is not None and tema not in TEMAS_SOPORTADOS:
        raise ErrorAPI(422, f"Tema no soportado. Opciones: {', '.join(TEMAS_SOPORTADOS)}.")

    with obtener_bd() as conn:
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")
        conn.execute(
            "UPDATE usuarios SET moneda = ?, idioma = ?, tema = ? WHERE id = ?",
            (
                moneda or usuario["moneda"],
                idioma or usuario["idioma"],
                tema or usuario["tema"],
                user_id,
            ),
        )
        return _armar_configuracion(conn, user_id)


def actualizar_notificaciones(user_id: str, cambios: dict) -> dict:
    campos_validos = ("general", "presupuesto", "pagos", "resumen", "consejos", "novedades")
    with obtener_bd() as conn:
        actual = sqlite_repo.obtener_notificaciones(conn, user_id)
        for k in campos_validos:
            if k in cambios and cambios[k] is not None:
                actual[k] = bool(cambios[k])
        conn.execute(
            """
            UPDATE configuraciones_notificacion
            SET general = ?, presupuesto = ?, pagos = ?, resumen = ?, consejos = ?, novedades = ?
            WHERE usuario_id = ?
            """,
            (
                int(actual["general"]),
                int(actual["presupuesto"]),
                int(actual["pagos"]),
                int(actual["resumen"]),
                int(actual["consejos"]),
                int(actual["novedades"]),
                user_id,
            ),
        )
        return actual


def actualizar_seguridad(user_id: str, cambios: dict) -> dict:
    with obtener_bd() as conn:
        actual = sqlite_repo.obtener_seguridad(conn, user_id)
        for k in ("dos_pasos", "alertas_acceso"):
            if k in cambios and cambios[k] is not None:
                actual[k] = bool(cambios[k])
        conn.execute(
            """
            UPDATE configuraciones_seguridad
            SET dos_pasos = ?, alertas_acceso = ?
            WHERE usuario_id = ?
            """,
            (int(actual["dos_pasos"]), int(actual["alertas_acceso"]), user_id),
        )
        return actual


def obtener_privacidad() -> dict:
    return {
        "ultima_actualizacion_terminos": "1 de noviembre de 2026",
        "terminos": TERMINOS_CONDICIONES,
        "politica_privacidad": POLITICA_PRIVACIDAD,
    }
