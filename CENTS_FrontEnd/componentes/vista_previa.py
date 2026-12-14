"""CENTS - Vista previa de comprobantes: imágenes en una ventana; PDF con el visor del sistema."""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

import webbrowser
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from tema import tema
from componentes.tarjetas import BotonPrimario
from componentes.avisos import mostrar_aviso

EXT_IMAGEN = (".png", ".jpg", ".jpeg")


class ModalVistaPrevia(ModalView):
    def __init__(self, ruta, **kwargs):
        ancho, alto = min(720, Window.width - 80), min(560, Window.height - 60)
        super().__init__(size_hint=(None, None), size=(ancho, alto), auto_dismiss=True, background_color=[0, 0, 0, 0.6], **kwargs)
        tarjeta = BoxLayout(orientation="vertical", padding=[24, 20, 24, 20], spacing=12)
        tarjeta.bind(pos=self._fondo, size=self._fondo)
        lbl = Label(text=f"[b]{os.path.basename(ruta).replace('[', '(').replace(']', ')')}[/b]", markup=True, font_size="14sp",
                    color=tema.texto_principal, size_hint_y=None, height=24, halign="left", shorten=True, shorten_from="right")
        lbl.bind(size=lbl.setter("text_size"))
        tarjeta.add_widget(lbl)
        tarjeta.add_widget(Image(source=ruta))
        cerrar = BotonPrimario(text="Cerrar", size_hint_y=None, height=42)
        cerrar.bind(on_release=lambda *a: self.dismiss())
        tarjeta.add_widget(cerrar)
        self.add_widget(tarjeta)

    def _fondo(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[16])


def ver_comprobante(ruta):
    if not ruta or not os.path.isfile(ruta):
        mostrar_aviso("No se encontró el archivo.", "error")
        return
    if ruta.lower().endswith(EXT_IMAGEN):
        ModalVistaPrevia(ruta).open()
        return
    try:  # PDF u otros: se abre con el visor del sistema
        os.startfile(ruta) if hasattr(os, "startfile") else webbrowser.open("file://" + ruta)
    except Exception:
        mostrar_aviso("No se pudo abrir el archivo.", "error")
