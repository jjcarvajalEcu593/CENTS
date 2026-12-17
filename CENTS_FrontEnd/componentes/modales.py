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

from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from tema import tema
from componentes.tarjetas import BotonPrimario, InsigniaIcono

from componentes.modales_edicion import (  # noqa: F401
    ModalNuevoGasto,
    ModalNuevoIngreso,
    ModalNuevoPresupuesto,
    ModalNuevaInversionFija,
    ModalNuevaInversionVariable,
)


def _auto_label(texto, tam_sp=12, color=None, bold=False, markup=False, halign="left", valign="top"):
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


class ModalConsejos(ModalView):
    """Ventana modal de Consejos Financieros y recomendaciones prácticas."""
    def __init__(self, **kwargs):
        super().__init__(
            size_hint=(0.92, None),
            height=min(Window.height * 0.80, dp(560)),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs,
        )
        self._construir_ui()

    def _construir_ui(self):
        tarjeta = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(12),
        )
        tarjeta.bind(pos=lambda w, *a: self._redibujar_tarjeta(w), size=lambda w, *a: self._redibujar_tarjeta(w))
        self._redibujar_tarjeta(tarjeta)

        encabezado = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        encabezado.bind(minimum_height=encabezado.setter("height"))
        encabezado.add_widget(_auto_label("Consejos Financieros", tam_sp=18, color=tema.texto_principal, bold=True))
        encabezado.add_widget(_auto_label(
            "Recomendaciones prácticas para cuidar tu dinero en el día a día.",
            tam_sp=12,
            color=tema.texto_secundario,
        ))
        tarjeta.add_widget(encabezado)

        scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False, bar_width=dp(4))
        cuerpo = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=None)
        cuerpo.bind(minimum_height=cuerpo.setter("height"))

        caja_consejo = BoxLayout(
            orientation="horizontal",
            padding=dp(14),
            spacing=dp(12),
            size_hint_y=None,
        )
        caja_consejo.bind(
            minimum_height=caja_consejo.setter("height"),
            pos=lambda w, *a: self._redibujar_caja_consejo(w),
            size=lambda w, *a: self._redibujar_caja_consejo(w),
        )
        caja_consejo.add_widget(
            InsigniaIcono("lightbulb-on-outline", tam=dp(42), relleno=True, pos_hint={"center_y": 0.5})
        )

        col_dia = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
        col_dia.bind(minimum_height=col_dia.setter("height"))
        col_dia.add_widget(_auto_label("CONSEJO DEL DÍA", tam_sp=11, color=tema.primario, bold=True))
        col_dia.add_widget(_auto_label(
            "Revisa tus gastos cada semana para mantener tu presupuesto. Pequeñas revisiones periódicas evitan sorpresas a fin de mes.",
            tam_sp=12,
            color=tema.texto_principal,
        ))
        caja_consejo.add_widget(col_dia)
        self._redibujar_caja_consejo(caja_consejo)
        cuerpo.add_widget(caja_consejo)

        cuerpo.add_widget(_auto_label("MÁS RECOMENDACIONES", tam_sp=11, color=tema.texto_atenuado, bold=True))

        lista_rec = [
            ("Automatiza tu ahorro", "Aparta un monto fijo apenas recibas tus ingresos.", "piggy-bank-outline"),
            ("Controla los gastos hormiga", "Identifica pequeños consumos diarios que suman al final del mes.", "magnify"),
            ("Crea un fondo de emergencia", "Procura destinar un pequeño porcentaje para imprevistos.", "shield-check-outline"),
        ]

        for titulo, desc, nombre_icono in lista_rec:
            fila = BoxLayout(orientation="horizontal", spacing=dp(12), size_hint_y=None)
            fila.bind(minimum_height=fila.setter("height"))
            fila.add_widget(InsigniaIcono(nombre_icono, tam=dp(38), pos_hint={"center_y": 0.5}))

            col_txt = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_y=None)
            col_txt.bind(minimum_height=col_txt.setter("height"))
            col_txt.add_widget(_auto_label(titulo, tam_sp=12.5, color=tema.texto_principal, bold=True))
            col_txt.add_widget(_auto_label(desc, tam_sp=11, color=tema.texto_secundario))
            fila.add_widget(col_txt)
            cuerpo.add_widget(fila)

        scroll.add_widget(cuerpo)
        tarjeta.add_widget(scroll)

        btn_entendido = BotonPrimario(text="Entendido", size_hint_y=None, height=dp(44))
        btn_entendido.font_size = sp(13)
        btn_entendido.bind(on_release=lambda *a: self.dismiss())
        tarjeta.add_widget(btn_entendido)

        self.add_widget(tarjeta)

    def _redibujar_tarjeta(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(16)])

    def _redibujar_caja_consejo(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_resaltado)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(10)])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(10)), width=1)