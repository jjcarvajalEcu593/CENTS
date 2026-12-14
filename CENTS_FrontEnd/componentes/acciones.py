"""CENTS - Botones de acción de una fila de tabla: editar (lápiz) y eliminar (papelera)."""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from tema import tema
from iconos import glifo


def crear_acciones(al_editar, al_eliminar, size_hint_x=0.08, tam_fuente="15sp"):
    caja = BoxLayout(orientation="horizontal", size_hint_x=size_hint_x, spacing=2)
    for icono, color, callback in (("pencil-outline", tema.primario, al_editar), ("trash-can-outline", tema.peligro, al_eliminar)):
        b = Button(text=glifo(icono), font_name="Icons", font_size=tam_fuente, color=color, background_color=[0, 0, 0, 0])
        b.efecto_color = color
        b.bind(on_release=lambda *a, cb=callback: cb())
        caja.add_widget(b)
    return caja
