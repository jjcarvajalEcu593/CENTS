"""
CENTS - Selector de fecha (calendario mensual)
    ModalCalendario(fecha_inicial, al_elegir=funcion).open()      # funcion(date)
"""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

import calendar
from datetime import date
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget
from tema import tema
from iconos import glifo
from utilidades import MESES

DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


class ModalCalendario(ModalView):
    def __init__(self, fecha=None, al_elegir=None, **kwargs):
        ancho = min(Window.width * 0.90, dp(340))
        alto = min(Window.height * 0.72, dp(400))
        super().__init__(
            size_hint=(None, None),
            size=(ancho, alto),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs,
        )
        self._sel = fecha or date.today()
        self._mes = (self._sel.year, self._sel.month)
        self._al_elegir = al_elegir
        tarjeta = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        tarjeta.bind(pos=self._fondo, size=self._fondo)

        enc = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(38), spacing=dp(6))
        enc.add_widget(self._flecha("chevron-left", -1))
        self.lbl_mes = Label(text="", font_size=sp(15), bold=True, color=tema.texto_principal)
        enc.add_widget(self.lbl_mes)
        enc.add_widget(self._flecha("chevron-right", 1))
        tarjeta.add_widget(enc)

        semana = GridLayout(cols=7, size_hint_y=None, height=dp(24))
        for d in DIAS:
            semana.add_widget(Label(text=d, font_size=sp(11), bold=True, color=tema.texto_atenuado))
        tarjeta.add_widget(semana)

        self.grid = GridLayout(cols=7, spacing=dp(4))
        tarjeta.add_widget(self.grid)

        pie = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(40))
        btn_hoy = Button(text="Hoy", font_size=sp(13), bold=True, color=tema.primario, background_color=[0, 0, 0, 0])
        btn_hoy.bind(on_release=lambda *a: self._elegir(date.today()))
        btn_cancelar = Button(text="Cancelar", font_size=sp(13), bold=True, color=tema.texto_secundario, background_color=[0, 0, 0, 0])
        btn_cancelar.bind(on_release=lambda *a: self.dismiss())
        pie.add_widget(btn_hoy)
        pie.add_widget(btn_cancelar)
        tarjeta.add_widget(pie)
        self.add_widget(tarjeta)
        self._pintar()

    def _fondo(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(16)])

    def _flecha(self, icono, delta):
        b = Button(
            text=glifo(icono),
            font_name="Icons",
            font_size=sp(22),
            color=tema.texto_secundario,
            background_color=[0, 0, 0, 0],
            size_hint=(None, 1),
            width=dp(36),
        )
        b.bind(on_release=lambda *a: self._cambiar_mes(delta))
        return b

    def _cambiar_mes(self, delta):
        y, m = self._mes
        m += delta
        if m < 1:
            y, m = y - 1, 12
        elif m > 12:
            y, m = y + 1, 1
        self._mes = (y, m)
        self._pintar()

    def _pintar(self):
        y, m = self._mes
        self.lbl_mes.text = f"{MESES[m - 1]} {y}"
        self.grid.clear_widgets()
        hoy = date.today()
        for semana in calendar.monthcalendar(y, m):
            for dia in semana:
                if dia == 0:
                    self.grid.add_widget(Widget())
                    continue
                f = date(y, m, dia)
                activo = (f == self._sel)
                b = Button(
                    text=str(dia),
                    font_size=sp(13),
                    bold=activo,
                    background_color=[0, 0, 0, 0],
                    color=[1, 1, 1, 1] if activo else tema.texto_principal,
                )
                b.efecto_radio = dp(17)
                b.efecto_sobre_primario = activo
                b.bind(
                    pos=lambda w, *a, ac=activo, h=(f == hoy): self._estilo(w, ac, h),
                    size=lambda w, *a, ac=activo, h=(f == hoy): self._estilo(w, ac, h),
                )
                b.bind(on_release=lambda w, ff=f: self._elegir(ff))
                self.grid.add_widget(b)

    def _estilo(self, w, activo, es_hoy):
        w.canvas.before.clear()
        with w.canvas.before:
            if activo:
                Color(*tema.primario)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(17)])
            elif es_hoy:
                Color(*tema.primario)
                Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(17)), width=1.2)

    def _elegir(self, fecha):
        self.dismiss()
        if self._al_elegir:
            self._al_elegir(fecha)
