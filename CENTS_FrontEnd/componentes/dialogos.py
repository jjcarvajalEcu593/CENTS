"""
CENTS - Diálogos de decisión

    ModalConfirmar("Eliminar gasto", "¿Seguro...?", texto_confirmar="Eliminar", al_confirmar=funcion).open()
    ModalDecision("¿Guardar los cambios?", "...", [("Descartar", f1, "contorno"), ("Guardar", f2, "primario")]).open()

Estilos de botón: "primario" (azul), "peligro" (rojo) y "contorno".
"""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from tema import tema
from componentes.tarjetas import BotonPrimario


class ModalDecision(ModalView):
    def __init__(self, titulo, mensaje, botones, ancho=440, **kwargs):
        super().__init__(size_hint=(None, None), size=(ancho, 232), auto_dismiss=True, background_color=[0, 0, 0, 0.55], **kwargs)
        tarjeta = BoxLayout(orientation="vertical", padding=[28, 24, 28, 24], spacing=12)
        tarjeta.bind(pos=self._fondo, size=self._fondo)
        lbl_t = Label(text=f"[b]{titulo}[/b]", markup=True, font_size="18sp", color=tema.texto_principal, size_hint_y=None, height=28, halign="left")
        lbl_t.bind(size=lbl_t.setter("text_size"))
        lbl_m = Label(text=mensaje, font_size="13sp", color=tema.texto_secundario, halign="left", valign="top")
        lbl_m.bind(size=lbl_m.setter("text_size"))
        tarjeta.add_widget(lbl_t)
        tarjeta.add_widget(lbl_m)
        fila = BoxLayout(orientation="horizontal", spacing=12, size_hint_y=None, height=44)
        for texto, callback, estilo in botones:
            fila.add_widget(self._boton(texto, callback, estilo))
        tarjeta.add_widget(fila)
        self.add_widget(tarjeta)

    def _fondo(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[16])

    def _boton(self, texto, callback, estilo):
        if estilo == "primario":
            b = BotonPrimario(text=texto)
        else:
            peligro = estilo == "peligro"
            b = Button(text=texto, font_size="14sp", bold=True, background_color=[0, 0, 0, 0], color=[1, 1, 1, 1] if peligro else tema.texto_secundario)
            b.efecto_sobre_primario = peligro
            b.bind(pos=lambda w, *a: self._dibujar(w, peligro), size=lambda w, *a: self._dibujar(w, peligro))
            self._dibujar(b, peligro)
        b.bind(on_release=lambda *a: self._pulsar(callback))
        return b

    def _dibujar(self, w, peligro):
        w.canvas.before.clear()
        with w.canvas.before:
            if peligro:
                Color(*tema.peligro)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[8])
            else:
                Color(*tema.borde)
                Line(rounded_rectangle=(w.x, w.y, w.width, w.height, 8), width=1)

    def _pulsar(self, callback):
        self.dismiss()
        if callback:
            Clock.schedule_once(lambda dt: callback(), 0.05)


class ModalConfirmar(ModalDecision):
    def __init__(self, titulo, mensaje, texto_confirmar="Eliminar", al_confirmar=None, peligro=True, **kwargs):
        super().__init__(titulo, mensaje, [("Cancelar", None, "contorno"), (texto_confirmar, al_confirmar, "peligro" if peligro else "primario")], **kwargs)
