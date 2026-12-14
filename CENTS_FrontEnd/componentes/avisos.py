"""
CENTS - Avisos (toasts)
    mostrar_aviso("Gasto guardado")                  # verde
    mostrar_aviso("Monto inválido", "error")         # rojo
    mostrar_aviso("Recuerda guardar", "info")        # azul
Aparecen abajo al centro, se desvanecen solos y se apilan si hay varios.
"""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from tema import tema
from iconos import glifo

_ESTILOS = {
    "ok": ("check-circle-outline", lambda: tema.exito),
    "error": ("alert-circle-outline", lambda: tema.peligro),
    "info": ("information-outline", lambda: tema.primario),
}
_ACTIVOS = []


class Aviso(BoxLayout):
    def __init__(self, texto, tipo="ok", **kwargs):
        super().__init__(orientation="horizontal", size_hint=(None, None), height=44, padding=[14, 0, 18, 0], spacing=10, **kwargs)
        icono, color = _ESTILOS.get(tipo, _ESTILOS["ok"])
        self.ico = Label(text=glifo(icono), font_name="Icons", font_size="20sp", color=color(), size_hint=(None, 1), width=24)
        self.lbl = Label(text=texto, font_size="13sp", color=[1, 1, 1, 1], size_hint=(None, 1), halign="left", valign="middle", shorten=True, shorten_from="right")
        self.lbl.texture_update()
        self.lbl.width = min(max(self.lbl.texture_size[0], 40), 480)
        self.lbl.bind(size=self.lbl.setter("text_size"))
        self.add_widget(self.ico)
        self.add_widget(self.lbl)
        self.width = 14 + 24 + 10 + self.lbl.width + 18
        self.bind(pos=self._dibujar, size=self._dibujar)

    def _dibujar(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(0.09, 0.13, 0.20, 0.97)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[12])

    def reubicar(self, indice):
        self.x = (Window.width - self.width) / 2
        self.y = 32 + indice * 52


def _reubicar_todos(*args):
    for i, a in enumerate(_ACTIVOS):
        a.reubicar(i)


def _retirar(aviso):
    if aviso in _ACTIVOS:
        _ACTIVOS.remove(aviso)
    if aviso.parent is not None:
        Window.remove_widget(aviso)
    _reubicar_todos()


def mostrar_aviso(texto, tipo="ok", duracion=2.6):
    aviso = Aviso(texto, tipo)
    aviso.opacity = 0
    _ACTIVOS.append(aviso)
    Window.add_widget(aviso)
    _reubicar_todos()
    Animation(opacity=1, d=0.18).start(aviso)

    def ocultar(dt):
        anim = Animation(opacity=0, d=0.3)
        anim.bind(on_complete=lambda *a: _retirar(aviso))
        anim.start(aviso)
    Clock.schedule_once(ocultar, duracion)
    return aviso


Window.bind(size=_reubicar_todos)
