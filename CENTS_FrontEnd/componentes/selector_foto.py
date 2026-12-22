"""
CENTS - Selector de foto de perfil y comprobantes.
En escritorio usa tkinter; en Android o entornos sin tkinter falla de forma segura sin cerrar la app.
"""
import os
import sys

_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.clock import Clock
from kivy.logger import Logger
from kivy.utils import platform

from componentes.avisos import mostrar_aviso
from estado_app import estado

LIMITE_BYTES = 5 * 1024 * 1024


def _es_android():
    if "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ:
        return True
    try:
        return platform == "android"
    except Exception:
        return False


def _con_permisos_android(accion):
    """Pide permisos de lectura en Android (incluye Android 13+) y luego ejecuta `accion()`."""
    try:
        from android.permissions import Permission, request_permissions

        permisos = [Permission.READ_EXTERNAL_STORAGE]
        if hasattr(Permission, "READ_MEDIA_IMAGES"):
            permisos.append(Permission.READ_MEDIA_IMAGES)

        def _callback(permissions, grants):
            Clock.schedule_once(lambda dt: accion())

        request_permissions(permisos, _callback)
    except Exception as e:
        Logger.warning(f"CENTS: no se pudieron pedir permisos ({e})")
        accion()


def _procesar_foto_elegida(ruta):
    """Valida el tamaño máximo (5 MB) y establece la foto de perfil."""
    if not ruta:
        return
    try:
        if os.path.exists(ruta) and os.path.getsize(ruta) > LIMITE_BYTES:
            mostrar_aviso("La imagen supera los 5 MB. Elige una más liviana.", "error")
            return
    except Exception as e:
        Logger.warning(f"CENTS: no se pudo leer el tamaño de la foto ({e})")
    estado.establecer_foto(ruta)


def elegir_foto():
    """Pide una imagen PNG/JPG (máx. 5 MB) y la establece como foto de perfil."""
    if _es_android():
        def _abrir():
            try:
                from plyer import filechooser

                filechooser.open_file(
                    title="Elegir foto de perfil",
                    filters=[("Imágenes PNG o JPG", "*.png", "*.jpg", "*.jpeg")],
                    on_selection=lambda sel: Clock.schedule_once(
                        lambda dt: _procesar_foto_elegida(sel[0]) if sel else None
                    ),
                )
            except Exception as e:
                Logger.warning(f"CENTS: error al abrir galería en Android ({e})")
                mostrar_aviso("No se pudo abrir la galería.", "error")

        _con_permisos_android(_abrir)
        return

    ruta = ""
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox

        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        ruta = filedialog.askopenfilename(
            parent=raiz,
            title="Elegir foto de perfil",
            filetypes=[("Imágenes PNG o JPG", "*.png *.jpg *.jpeg")],
        )
        if ruta and os.path.getsize(ruta) > LIMITE_BYTES:
            messagebox.showwarning(
                "CENTS",
                "La imagen supera los 5 MB. Elige una más liviana.",
                parent=raiz,
            )
            ruta = ""
        raiz.destroy()
    except (ImportError, Exception) as e:
        Logger.warning(f"CENTS: no se pudo abrir el selector de fotos ({e})")
        return

    if ruta:
        estado.establecer_foto(ruta)


def elegir_comprobante(on_elegir=None):
    """Pide un comprobante (PNG, JPG o PDF). En Android usa plyer; en escritorio usa tkinter."""
    if _es_android():
        def _abrir():
            try:
                from plyer import filechooser

                filechooser.open_file(
                    title="Adjuntar comprobante",
                    filters=[("Comprobantes", "*.png", "*.jpg", "*.jpeg", "*.pdf")],
                    on_selection=lambda sel: Clock.schedule_once(
                        lambda dt: on_elegir(sel[0]) if (sel and on_elegir) else None
                    ),
                )
            except Exception as e:
                Logger.warning(f"CENTS: error al abrir archivos en Android ({e})")
                mostrar_aviso("No se pudo abrir el selector de archivos.", "error")

        _con_permisos_android(_abrir)
        return ""

    try:
        import tkinter as tk
        from tkinter import filedialog

        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        ruta = filedialog.askopenfilename(
            parent=raiz,
            title="Adjuntar comprobante",
            filetypes=[("Comprobantes", "*.png *.jpg *.jpeg *.pdf")],
        )
        raiz.destroy()
        if ruta and on_elegir:
            on_elegir(ruta)
        return ruta or ""
    except (ImportError, Exception) as e:
        Logger.warning(f"CENTS: no se pudo abrir el selector de archivos ({e})")
        return ""
