"""
CENTS - Selector de foto de perfil y comprobantes.
En escritorio usa tkinter; en Android o entornos sin tkinter falla de forma segura sin cerrar la app.
"""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.logger import Logger
from estado_app import estado

LIMITE_BYTES = 5 * 1024 * 1024


def _es_android():
    if "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ:
        return True
    try:
        from kivy.utils import platform
        return platform == "android"
    except Exception:
        return False


def elegir_foto():
    """Pide una imagen PNG/JPG (máx. 5 MB) y la establece como foto de perfil."""
    if _es_android():
        Logger.info("CENTS: selector gráfico de fotos no disponible en Android sin proveedor nativo.")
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
            messagebox.showwarning("CENTS", "La imagen supera los 5 MB. Elige una más liviana.", parent=raiz)
            ruta = ""
        raiz.destroy()
    except (ImportError, Exception) as e:
        Logger.warning(f"CENTS: no se pudo abrir el selector de fotos ({e})")
        return
    if ruta:
        estado.establecer_foto(ruta)


def elegir_comprobante():
    """Pide un comprobante (PNG, JPG o PDF) y devuelve su ruta ('' si se cancela)."""
    if _es_android():
        Logger.info("CENTS: selector de archivos no disponible en Android sin proveedor nativo.")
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
        return ruta or ""
    except (ImportError, Exception) as e:
        Logger.warning(f"CENTS: no se pudo abrir el selector de archivos ({e})")
        return ""
