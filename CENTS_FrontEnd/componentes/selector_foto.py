"""
CENTS - Selector de foto de perfil, cámara y comprobantes.
En escritorio usa tkinter; en Android o entornos sin tkinter falla de forma segura sin cerrar la app.
"""
import os
import sys
import tempfile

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


def _con_permisos_android(accion, incluir_camara=False):
    """Pide permisos en Android (incluye Android 13+ y cámara opcional) y ejecuta `accion()`."""
    try:
        from android.permissions import Permission, request_permissions

        permisos = [Permission.READ_EXTERNAL_STORAGE]
        if hasattr(Permission, "READ_MEDIA_IMAGES"):
            permisos.append(Permission.READ_MEDIA_IMAGES)
        if incluir_camara and hasattr(Permission, "CAMERA"):
            permisos.append(Permission.CAMERA)

        def _callback(permissions, grants):
            Clock.schedule_once(lambda dt: accion(), 0)

        request_permissions(permisos, _callback)
    except Exception as e:
        Logger.warning(f"CENTS: no se pudieron pedir permisos ({e})")
        Clock.schedule_once(lambda dt: accion(), 0)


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
                        lambda dt, s=sel: _procesar_foto_elegida(s[0]) if s else None,
                        0,
                    ),
                )
            except Exception as e:
                Logger.warning(f"CENTS: error al abrir galería en Android ({e})")
                Clock.schedule_once(
                    lambda dt: mostrar_aviso("No se pudo abrir la galería.", "error"),
                    0,
                )

        _con_permisos_android(_abrir, incluir_camara=False)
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


def tomar_foto_camara():
    """Abre la cámara en Android para tomar la foto de perfil."""
    if not _es_android():
        mostrar_aviso("La cámara directa solo está disponible en Android.", "info")
        return

    def _capturar():
        try:
            from plyer import camera

            destino = os.path.join(tempfile.gettempdir(), "cents_perfil.jpg")

            def _on_complete(filepath):
                ruta_final = filepath or (destino if os.path.exists(destino) else "")
                Clock.schedule_once(
                    lambda dt, r=ruta_final: _procesar_foto_elegida(r),
                    0,
                )

            camera.take_picture(filename=destino, on_complete=_on_complete)
        except Exception as e:
            Logger.warning(f"CENTS: error al abrir cámara en Android ({e})")
            Clock.schedule_once(
                lambda dt: mostrar_aviso("No se pudo abrir la cámara.", "error"),
                0,
            )

    _con_permisos_android(_capturar, incluir_camara=True)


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
                        lambda dt, s=sel: on_elegir(s[0]) if (s and on_elegir) else None,
                        0,
                    ),
                )
            except Exception as e:
                Logger.warning(f"CENTS: error al abrir archivos en Android ({e})")
                Clock.schedule_once(
                    lambda dt: mostrar_aviso("No se pudo abrir el selector de archivos.", "error"),
                    0,
                )

        _con_permisos_android(_abrir, incluir_camara=False)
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
