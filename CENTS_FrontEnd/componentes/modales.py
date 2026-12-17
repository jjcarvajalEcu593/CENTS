"""
CENTS - Ventanas Modales y Cuadros de Diálogo
- ModalNuevoGasto
- ModalNuevoIngreso
- ModalConsejos (Consejos Financieros)
- ModalNuevoPresupuesto
"""

import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.uix.modalview import ModalView
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line
from tema import tema
from estado_app import estado
from componentes.tarjetas import EntradaTexto, EntradaEstilizada, BotonPrimario, InsigniaIcono
from iconos import con_icono

# Los formularios de nuevo gasto / ingreso / presupuesto / inversiones viven en modales_edicion.py (mismo diseño, con validación)
from componentes.modales_edicion import (  # noqa: F401
    ModalNuevoGasto,
    ModalNuevoIngreso,
    ModalNuevoPresupuesto,
    ModalNuevaInversionFija,
    ModalNuevaInversionVariable,
)


class ModalConsejos(ModalView):
    """Ventana modal de Consejos Financieros y recomendaciones prácticas."""
    def __init__(self, **kwargs):
        super().__init__(
            size_hint=(0.92, None),
            height=min(Window.height * 0.82, dp(570)),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs
        )
        self._construir_ui()
        
    def _construir_ui(self):
        tarjeta = BoxLayout(orientation="vertical", padding=[dp(18), dp(18), dp(18), dp(18)], spacing=dp(12))
        with tarjeta.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=tarjeta.pos, size=tarjeta.size, radius=[16])
        tarjeta.bind(pos=lambda w, *a: self._redibujar_tarjeta(w), size=lambda w, *a: self._redibujar_tarjeta(w))
        
        encabezado = BoxLayout(orientation="vertical", size_hint_y=None, height=50, spacing=4)
        lbl_t = Label(text="[b]Consejos Financieros[/b]", markup=True, font_size="20sp", color=tema.texto_principal, halign="left")
        lbl_t.bind(size=lbl_t.setter('text_size'))
        lbl_sub = Label(text="Recomendaciones prácticas para cuidar tu dinero en el día a día.", font_size="13sp", color=tema.texto_secundario, halign="left")
        lbl_sub.bind(size=lbl_sub.setter('text_size'))
        encabezado.add_widget(lbl_t)
        encabezado.add_widget(lbl_sub)
        tarjeta.add_widget(encabezado)
        
        caja_consejo = BoxLayout(orientation="horizontal", padding=[16, 14, 16, 14], spacing=14, size_hint_y=None, height=104)
        caja_consejo.bind(pos=lambda w, *a: self._redibujar_caja_consejo(w), size=lambda w, *a: self._redibujar_caja_consejo(w))
        self._redibujar_caja_consejo(caja_consejo)
        
        caja_consejo.add_widget(InsigniaIcono("lightbulb-on-outline", tam=46, relleno=True, pos_hint={"center_y": 0.5}))
        
        col_dia = BoxLayout(orientation="vertical", spacing=4)
        lbl_dia_t = Label(text="[b]CONSEJO DEL DÍA[/b]", markup=True, font_size="11sp", color=tema.primario, size_hint_y=None, height=18, halign="left")
        lbl_dia_t.bind(size=lbl_dia_t.setter('text_size'))
        col_dia.add_widget(lbl_dia_t)
        
        lbl_dia_cuerpo = Label(
            text="Revisa tus gastos cada semana para mantener tu presupuesto.\nPequeñas revisiones periódicas evitan sorpresas a fin de mes.",
            font_size="12sp",
            color=tema.texto_principal,
            halign="left",
            valign="top"
        )
        lbl_dia_cuerpo.bind(size=lbl_dia_cuerpo.setter('text_size'))
        col_dia.add_widget(lbl_dia_cuerpo)
        caja_consejo.add_widget(col_dia)
        tarjeta.add_widget(caja_consejo)
        
        lbl_mas = Label(text="MÁS RECOMENDACIONES", font_size="11sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=20, halign="left")
        lbl_mas.bind(size=lbl_mas.setter('text_size'))
        tarjeta.add_widget(lbl_mas)
        
        lista_rec = [
            ("Automatiza tu ahorro", "Aparta un monto fijo apenas recibas tus ingresos.", "piggy-bank-outline"),
            ("Controla los gastos hormiga", "Identifica pequeños consumos diarios que suman al final del mes.", "magnify"),
            ("Crea un fondo de emergencia", "Procura destinar un pequeño porcentaje para imprevistos.", "shield-check-outline")
        ]
        
        caja_rec = BoxLayout(orientation="vertical", spacing=10, size_hint_y=None)
        caja_rec.bind(minimum_height=caja_rec.setter('height'))
        
        for titulo, desc, nombre_icono in lista_rec:
            fila = BoxLayout(orientation="horizontal", spacing=14, size_hint_y=None, height=48)
            fila.add_widget(InsigniaIcono(nombre_icono, tam=40, pos_hint={"center_y": 0.5}))
            
            col_txt = BoxLayout(orientation="vertical", spacing=2)
            lbl_rt = Label(text=f"[b]{titulo}[/b]", markup=True, font_size="13sp", color=tema.texto_principal, halign="left")
            lbl_rt.bind(size=lbl_rt.setter('text_size'))
            lbl_rd = Label(text=desc, font_size="11sp", color=tema.texto_secundario, halign="left")
            lbl_rd.bind(size=lbl_rd.setter('text_size'))
            col_txt.add_widget(lbl_rt)
            col_txt.add_widget(lbl_rd)
            fila.add_widget(col_txt)
            caja_rec.add_widget(fila)
            
        tarjeta.add_widget(caja_rec)
        tarjeta.add_widget(Widget())
        
        btn_entendido = BotonPrimario(text="Entendido", size_hint_y=None, height=44)
        btn_entendido.bind(on_release=lambda *a: self.dismiss())
        tarjeta.add_widget(btn_entendido)
        
        self.add_widget(tarjeta)
        
    def _redibujar_tarjeta(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[16])
            
    def _redibujar_caja_consejo(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_resaltado)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[10])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, 10), width=1)
