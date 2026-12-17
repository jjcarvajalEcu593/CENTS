"""
CENTS - Pantalla de Inicio (Dashboard Principal)
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.properties import ObjectProperty
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.core.window import Window
from kivy.metrics import dp, sp
from tema import tema
from estado_app import estado
from iconos import con_icono, texto_variacion
from utilidades import MESES_ABREV
from componentes.tarjetas import TarjetaBase, TarjetaMetrica
from componentes.graficos import ContenedorGraficoDonut, WidgetGraficoBarras


class VistaInicio(ScrollView):
    al_ver_todos_los_gastos = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self._construir_ui()
        self._actualizar_graficos()
        estado.bind(
            total_gastado=self.actualizar_datos,
            presupuesto_total=self.actualizar_datos,
            gastos=self.actualizar_datos,
        )

    def _construir_ui(self):
        self.contenedor = contenedor = BoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=[dp(16), dp(16), dp(16), dp(24)],
            size_hint_y=None,
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        # 1. Cuatro tarjetas métricas superiores (KPIs)
        self.fila_kpi = fila_kpi = GridLayout(cols=4, spacing=dp(12), size_hint_y=None, height=dp(120))

        self.tarjeta1 = TarjetaMetrica(
            titulo="Total gastado",
            valor=f"$ {estado.total_gastado:,.2f}",
            texto_badge=con_icono("8.2% vs. mes anterior", "trending-up"),
            es_positivo=True,
        )
        self.tarjeta2 = TarjetaMetrica(
            titulo="Presupuesto restante",
            valor=f"$ {estado.presupuesto_total - estado.total_gastado:,.2f}",
            subtitulo=f"De $ {estado.presupuesto_total:,.2f}",
        )
        self.tarjeta3 = TarjetaMetrica(
            titulo="Gasto promedio diario",
            valor=f"$ {estado.calcular_gasto_promedio():,.2f}",
            subtitulo="En los últimos 30 días",
        )
        self.tarjeta4 = TarjetaMetrica(
            titulo="Mayor categoría",
            valor="Alimentación",
            subtitulo="32% de tus gastos",
        )

        fila_kpi.add_widget(self.tarjeta1)
        fila_kpi.add_widget(self.tarjeta2)
        fila_kpi.add_widget(self.tarjeta3)
        fila_kpi.add_widget(self.tarjeta4)
        contenedor.add_widget(fila_kpi)

        # 2. Fila de Gráficos (Dona y Barras de 6 Meses)
        self.fila_graficos = fila_graficos = GridLayout(cols=2, spacing=dp(12), size_hint_y=None, height=dp(270))

        # Gráfico Izquierdo: Gastos por categoría
        self.tarjeta_dona = TarjetaBase(
            orientation="vertical",
            padding=[dp(16), dp(14), dp(16), dp(14)],
            spacing=dp(8),
        )
        enc_d = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(44), spacing=dp(2))
        self.lbl_dt = Label(text="[b]Gastos por categoría[/b]", markup=True, font_size=sp(15), color=tema.texto_principal, halign="left")
        self.lbl_dt.bind(size=self.lbl_dt.setter("text_size"))
        self.lbl_dsub = Label(text="Distribución de tus consumos", font_size=sp(12), color=tema.texto_atenuado, halign="left")
        self.lbl_dsub.bind(size=self.lbl_dsub.setter("text_size"))
        enc_d.add_widget(self.lbl_dt)
        enc_d.add_widget(self.lbl_dsub)
        self.tarjeta_dona.add_widget(enc_d)
        self.donut_widget = ContenedorGraficoDonut()
        self.tarjeta_dona.add_widget(self.donut_widget)
        fila_graficos.add_widget(self.tarjeta_dona)

        # Gráfico Derecho: Historial de gastos
        self.tarjeta_barras = TarjetaBase(
            orientation="vertical",
            padding=[dp(16), dp(14), dp(16), dp(14)],
            spacing=dp(8),
        )
        enc_b = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(44), spacing=dp(2))
        self.lbl_bt = Label(text="[b]Historial de gastos[/b]", markup=True, font_size=sp(15), color=tema.texto_principal, halign="left")
        self.lbl_bt.bind(size=self.lbl_bt.setter("text_size"))
        self.lbl_bsub = Label(text="Comparativa de los últimos 6 meses", font_size=sp(12), color=tema.texto_atenuado, halign="left")
        self.lbl_bsub.bind(size=self.lbl_bsub.setter("text_size"))
        enc_b.add_widget(self.lbl_bt)
        enc_b.add_widget(self.lbl_bsub)
        self.tarjeta_barras.add_widget(enc_b)

        self.grafico_barras = WidgetGraficoBarras(size_hint=(1, 1))
        self.tarjeta_barras.add_widget(self.grafico_barras)

        fila_meses = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(22), padding=[dp(20), 0, dp(20), 0])
        self.labels_meses = []
        for m in ["Jun", "Jul", "Ago", "Sep", "Oct", "Nov"]:
            lbl_m = Label(text=m, font_size=sp(11), color=tema.texto_atenuado, halign="center")
            self.labels_meses.append(lbl_m)
            fila_meses.add_widget(lbl_m)
        self.tarjeta_barras.add_widget(fila_meses)

        fila_graficos.add_widget(self.tarjeta_barras)
        contenedor.add_widget(fila_graficos)

        # 3. Tarjeta Inferior: Últimos movimientos
        self.tarjeta_tabla = TarjetaBase(
            orientation="vertical",
            padding=[dp(16), dp(14), dp(16), dp(14)],
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta_tabla.bind(minimum_height=self.tarjeta_tabla.setter("height"))

        enc_t = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(36))
        self.lbl_tt = Label(text="[b]Últimos movimientos[/b]", markup=True, font_size=sp(15), color=tema.texto_principal, halign="left")
        self.lbl_tt.bind(size=self.lbl_tt.setter("text_size"))
        enc_t.add_widget(self.lbl_tt)

        self.btn_ver_todos = Button(
            text=con_icono("Ver todos", "arrow-right", derecha=True),
            markup=True,
            font_size=sp(12.5),
            bold=True,
            color=tema.primario,
            background_color=[0, 0, 0, 0],
            size_hint=(None, 1),
            width=dp(100),
        )
        self.btn_ver_todos.bind(on_release=lambda *a: self.ver_todos())
        enc_t.add_widget(self.btn_ver_todos)
        self.tarjeta_tabla.add_widget(enc_t)

        # Encabezado de la tabla
        self.enc_col = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(34), padding=[dp(10), 0, dp(10), 0])
        self.enc_col.bind(pos=lambda w, *a: self._redibujar_enc_col(w), size=lambda w, *a: self._redibujar_enc_col(w))

        self.celdas_enc = [
            self._crear_celda_enc("DESCRIPCIÓN", size_hint_x=0.34),
            self._crear_celda_enc("CATEGORÍA", size_hint_x=0.22),
            self._crear_celda_enc("FECHA", size_hint_x=0.22),
            self._crear_celda_enc("MONTO", size_hint_x=0.22, alineacion="right"),
        ]
        for c in self.celdas_enc:
            self.enc_col.add_widget(c)
        self.tarjeta_tabla.add_widget(self.enc_col)

        # Filas
        self.caja_filas = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_y=None)
        self.caja_filas.bind(minimum_height=self.caja_filas.setter("height"))
        self._cargar_filas()
        self.tarjeta_tabla.add_widget(self.caja_filas)

        contenedor.add_widget(self.tarjeta_tabla)
        self.add_widget(contenedor)
        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()

    def _actualizar_responsive(self, *args):
        es_movil = Window.width < dp(700)
        if es_movil:
            self.contenedor.padding = [dp(12), dp(12), dp(12), dp(20)]
            self.fila_kpi.cols = 2
            self.fila_kpi.height = dp(252)
            self.fila_graficos.cols = 1
            self.fila_graficos.height = dp(550)
        else:
            self.contenedor.padding = [dp(24), dp(20), dp(24), dp(24)]
            self.fila_kpi.cols = 4
            self.fila_kpi.height = dp(120)
            self.fila_graficos.cols = 2
            self.fila_graficos.height = dp(270)

    def _crear_celda_enc(self, texto, size_hint_x=0.25, alineacion="left"):
        lbl = Label(
            text=texto,
            font_size=sp(10),
            bold=True,
            color=tema.texto_atenuado,
            size_hint_x=size_hint_x,
            halign=alineacion,
            shorten=True,
            shorten_from="right",
        )
        lbl.bind(size=lbl.setter("text_size"))
        tema.bind(texto_atenuado=lambda *a, l=lbl: setattr(l, "color", tema.texto_atenuado))
        return lbl

    def _redibujar_enc_col(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_sutil)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(6)])

    def _cargar_filas(self):
        self.caja_filas.clear_widgets()
        recientes = estado.gastos[:5]
        for item in recientes:
            fila = BoxLayout(
                orientation="horizontal",
                size_hint_y=None,
                height=dp(44),
                padding=[dp(10), 0, dp(10), 0],
                spacing=dp(4),
            )
            fila.bind(pos=lambda w, *a: self._redibujar_linea_fila(w), size=lambda w, *a: self._redibujar_linea_fila(w))

            lbl_desc = Label(
                text=f"[b]{item['descripcion']}[/b]",
                markup=True,
                font_size=sp(12),
                color=tema.texto_principal,
                size_hint_x=0.34,
                halign="left",
                shorten=True,
                shorten_from="right",
            )
            lbl_desc.bind(size=lbl_desc.setter("text_size"))
            fila.add_widget(lbl_desc)

            lbl_cat = Label(
                text=item["categoria"],
                font_size=sp(11.5),
                color=tema.texto_secundario,
                size_hint_x=0.22,
                halign="left",
                shorten=True,
                shorten_from="right",
            )
            lbl_cat.bind(size=lbl_cat.setter("text_size"))
            fila.add_widget(lbl_cat)

            lbl_fecha = Label(
                text=item["fecha"],
                font_size=sp(11),
                color=tema.texto_atenuado,
                size_hint_x=0.22,
                halign="left",
                shorten=True,
                shorten_from="right",
            )
            lbl_fecha.bind(size=lbl_fecha.setter("text_size"))
            fila.add_widget(lbl_fecha)

            lbl_monto = Label(
                text=f"[b]$ {item['monto']:,.2f}[/b]",
                markup=True,
                font_size=sp(12),
                color=tema.texto_principal,
                size_hint_x=0.22,
                halign="right",
                shorten=True,
                shorten_from="right",
            )
            lbl_monto.bind(size=lbl_monto.setter("text_size"))
            fila.add_widget(lbl_monto)

            self.caja_filas.add_widget(fila)

    def _redibujar_linea_fila(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.borde_claro)
            Line(points=[w.x, w.y, w.x + w.width, w.y], width=1)

    def _actualizar_graficos(self):
        """Dona, barras, % vs. mes anterior y 'Mayor categoría' calculados con los gastos reales."""
        categorias = estado.gastos_por_categoria_mes()
        if categorias:
            total = sum(m for _, m in categorias)
            self.donut_widget.establecer_datos(categorias, total)
            self.tarjeta4.actualizar_valor(categorias[0][0])
            self.tarjeta4.lbl_sub.text = f"{round(categorias[0][1] / total * 100)}% de tus gastos"
        elif estado.gastos_por_categoria_api:
            cats_api = [(c.get("categoria", "Otros"), float(c.get("monto", 0.0))) for c in estado.gastos_por_categoria_api]
            self.donut_widget.establecer_datos(cats_api, estado.total_gastado)
            self.tarjeta4.actualizar_valor(estado.mayor_categoria_api or cats_api[0][0])
            self.tarjeta4.lbl_sub.text = f"{int(estado.mayor_categoria_pct_api)}% de tus gastos"
        else:
            self.donut_widget.establecer_datos([], 0.0)
            self.tarjeta4.actualizar_valor("-")
            self.tarjeta4.lbl_sub.text = "Sin gastos este mes"

        meses = estado.gastos_ultimos_meses(6)
        if any(valor > 0 for _, valor in meses) or not estado.historial_mensual_api:
            self.grafico_barras.establecer_datos([valor for _, valor in meses])
            for lbl, (clave, _) in zip(self.labels_meses, meses):
                lbl.text = MESES_ABREV[clave[1] - 1]
        else:
            hist = estado.historial_mensual_api[-6:]
            self.grafico_barras.establecer_datos([float(h.get("total", 0.0)) for h in hist])
            for lbl, h in zip(self.labels_meses, hist):
                lbl.text = h.get("mes", lbl.text)

        var = estado.variacion_gastos()
        if var is None and estado.variacion_mes_api is not None and not categorias:
            var = estado.variacion_mes_api
        self.tarjeta1.badge.etiqueta.text = texto_variacion(var)

    def actualizar_datos(self, *args):
        self._actualizar_graficos()
        self.tarjeta1.actualizar_valor(f"$ {estado.total_gastado:,.2f}")
        self.tarjeta2.actualizar_valor(f"$ {estado.presupuesto_total - estado.total_gastado:,.2f}")
        self.tarjeta2.lbl_sub.text = f"De $ {estado.presupuesto_total:,.2f}"
        prom = estado.calcular_gasto_promedio()
        if prom == 0 and estado.gasto_promedio_diario > 0:
            prom = estado.gasto_promedio_diario
        self.tarjeta3.actualizar_valor(f"$ {prom:,.2f}")
        self._cargar_filas()

    def actualizar_tema(self, *args):
        self.tarjeta1.actualizar_tema()
        self.tarjeta2.actualizar_tema()
        self.tarjeta3.actualizar_tema()
        self.tarjeta4.actualizar_tema()
        self.lbl_dt.color = tema.texto_principal
        self.lbl_dsub.color = tema.texto_atenuado
        self.donut_widget.actualizar_tema()
        self.lbl_bt.color = tema.texto_principal
        self.lbl_bsub.color = tema.texto_atenuado
        self.grafico_barras.actualizar_canvas()
        for lbl_m in self.labels_meses:
            lbl_m.color = tema.texto_atenuado
        self.lbl_tt.color = tema.texto_principal
        self.btn_ver_todos.color = tema.primario
        self._redibujar_enc_col(self.enc_col)
        for c in self.celdas_enc:
            c.color = tema.texto_atenuado
        self._cargar_filas()

    def ver_todos(self):
        if self.al_ver_todos_los_gastos:
            self.al_ver_todos_los_gastos()
