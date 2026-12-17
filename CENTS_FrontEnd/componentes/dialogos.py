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
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from tema import tema
from componentes.tarjetas import BotonPrimario


def _auto_label(texto, tam_sp=13, color=None, bold=False, markup=False, halign="left", valign="top"):
    lbl = Label(
        text=f"[b]{texto}[/b]" if (bold and not markup) else texto,
        markup=(bold or markup),
        font_size=sp(tam_sp),
        color=color if color is not None else tema.texto_principal,
        halign=halign,
        valign=valign,
        size_hint_y=None,
    )
    lbl.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
    lbl.bind(texture_size=lambda w, ts: setattr(w, "height", ts[1]))
    return lbl


class ModalDecision(ModalView):
    def __init__(self, titulo, mensaje, botones, ancho=None, **kwargs):
        super().__init__(
            size_hint=(0.88, None),
            height=dp(210),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs,
        )
        tarjeta = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(14),
            size_hint_y=None,
        )
        tarjeta.bind(
            pos=self._fondo,
            size=self._fondo,
            minimum_height=lambda w, h: setattr(self, "height", max(dp(210), h)),
        )

        lbl_t = _auto_label(titulo, tam_sp=17, color=tema.texto_principal, bold=True)
        lbl_m = _auto_label(mensaje, tam_sp=13, color=tema.texto_secundario)
        tarjeta.add_widget(lbl_t)
        tarjeta.add_widget(lbl_m)

        fila = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(42))
        peso_btn = 1.0 / max(1, len(botones))
        for texto, callback, estilo in botones:
            btn = self._boton(texto, callback, estilo)
            btn.size_hint = (peso_btn, None)
            btn.height = dp(42)
            fila.add_widget(btn)
        tarjeta.add_widget(fila)
        self.add_widget(tarjeta)

    def _fondo(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(16)])

    def _boton(self, texto, callback, estilo):
        if estilo == "primario":
            b = BotonPrimario(text=texto)
            b.font_size = sp(12.5)
        else:
            peligro = estilo == "peligro"
            b = Button(
                text=texto,
                font_size=sp(12.5),
                bold=True,
                background_color=[0, 0, 0, 0],
                color=[1, 1, 1, 1] if peligro else tema.texto_secundario,
            )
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
                RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(8)])
            else:
                Color(*tema.borde)
                Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _pulsar(self, callback):
        self.dismiss()
        if callback:
            Clock.schedule_once(lambda dt: callback(), 0.05)


class ModalConfirmar(ModalDecision):
    def __init__(self, titulo, mensaje, texto_confirmar="Eliminar", al_confirmar=None, peligro=True, **kwargs):
        super().__init__(
            titulo,
            mensaje,
            [("Cancelar", None, "contorno"), (texto_confirmar, al_confirmar, "peligro" if peligro else "primario")],
            **kwargs,
        )
