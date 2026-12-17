"""
CENTS - Pantalla de Ingresos
Métricas de ingresos, filtros interactivos compactos (mes, categoría y método de cobro), búsqueda en vivo,
tabla deslizable horizontalmente y paginación fija.
"""

import math
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from tema import tema
from estado_app import estado, CATEGORIAS_INGRESO, METODOS_INGRESO
from iconos import con_icono, texto_variacion, texto_ahorro
from utilidades import mes_de, nombre_mes, etiqueta_mes_menu, meses_disponibles, fecha_orden
from componentes.tarjetas import TarjetaBase, TarjetaMetrica, EntradaTexto
from componentes.menu_filtro import abrir_menu
from componentes.paginacion import FilaPaginacion
from componentes.modales_edicion import ModalEditarIngreso
from componentes.acciones import crear_acciones
from componentes.dialogos import ModalConfirmar
from componentes.avisos import mostrar_aviso

TAMANO_PAGINA = 7
ETIQUETA_MES = "Este mes"
ETIQUETA_CATEGORIA = "Categoría"
ETIQUETA_METODO = "Método de cobro"

# Anchos fijos exactos en dp() para la tabla de Ingresos
ANCHO_COL = {
    "fecha": dp(85),
    "descripcion": dp(155),
    "categoria": dp(105),
    "metodo": dp(115),
    "monto": dp(90),
    "acciones": dp(80),
}
TOTAL_ANCHO_TABLA = sum(ANCHO_COL.values())  # dp(630)


def _auto_label(texto, tam_sp=12, color=None, bold=False, markup=False, halign="left", valign="middle"):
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


class VistaIngresos(ScrollView):
    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.filtro_busqueda = ""
        self.filtro_mes = None
        self.filtro_categoria = None
        self.filtro_metodo = None
        self.pagina = 1
        self._construir_ui()
        estado.bind(
            ingresos=self.refrescar_tabla,
            total_ingresado=self._actualizar_kpis,
            ingreso_mes_actual=self._actualizar_kpis,
            cargando=self.refrescar_tabla,
        )

    def _construir_ui(self):
        contenedor = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            padding=dp(12),
            size_hint_y=None,
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        # 1. Tres tarjetas métricas KPI
        self.fila_kpi = fila_kpi = GridLayout(cols=3, spacing=dp(12), size_hint_y=None, height=dp(120))

        self.tarjeta1 = TarjetaMetrica(
            titulo="Total Ingresado",
            valor=f"$ {estado.total_ingresado:,.2f}",
            texto_badge=texto_variacion(estado.variacion_ingresos()),
            es_positivo=True,
        )
        self.tarjeta2 = TarjetaMetrica(
            titulo="Ingreso Promedio Diario",
            valor=f"$ {estado.calcular_ingreso_promedio():,.2f}",
            subtitulo="En los últimos 30 días",
        )
        self.tarjeta3 = TarjetaMetrica(
            titulo="Ingresos del Mes Actual",
            valor=f"$ {estado.ingreso_mes_actual:,.2f}",
            texto_badge=texto_ahorro(estado.ahorro_mes()),
            es_positivo=True,
        )

        fila_kpi.add_widget(self.tarjeta1)
        fila_kpi.add_widget(self.tarjeta2)
        fila_kpi.add_widget(self.tarjeta3)
        contenedor.add_widget(fila_kpi)

        # 2. Tarjeta Principal: Todas las transacciones de Ingresos
        self.tarjeta = TarjetaBase(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta.bind(minimum_height=self.tarjeta.setter("height"))

        self.lbl_t = _auto_label(
            "Todas las transacciones de Ingresos",
            tam_sp=15,
            color=tema.texto_principal,
            bold=True,
        )
        self.tarjeta.add_widget(self.lbl_t)

        # Fila 1 de filtros: Búsqueda al 100%
        self.in_buscar = EntradaTexto(
            text="",
            hint_text="Buscar ingreso o descripción...",
            size_hint=(1, None),
            height=dp(40),
        )
        self.in_buscar.bind(text=self._al_buscar)
        self.tarjeta.add_widget(self.in_buscar)

        # Fila 2 de filtros: GridLayout 2x2 compacto
        self.grid_filtros = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        self.grid_filtros.bind(minimum_height=self.grid_filtros.setter("height"))

        self.btn_mes = self._crear_boton_filtro()
        self.btn_cat = self._crear_boton_filtro()
        self.btn_met = self._crear_boton_filtro()
        self.btn_mes.bind(on_release=lambda *a: self._abrir_menu_mes())
        self.btn_cat.bind(on_release=lambda *a: self._abrir_menu_categoria())
        self.btn_met.bind(on_release=lambda *a: self._abrir_menu_metodo())
        self.botones_filtros = [self.btn_mes, self.btn_cat, self.btn_met]
        for bf in self.botones_filtros:
            self.grid_filtros.add_widget(bf)

        self.btn_limpiar = Button(
            text="Limpiar filtros",
            font_size=sp(11),
            color=tema.texto_atenuado,
            halign="center",
            valign="middle",
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=dp(38),
        )
        self.btn_limpiar.bind(
            size=self.btn_limpiar.setter("text_size"),
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            state=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_limpiar.bind(on_release=lambda *a: self._limpiar_filtros())
        self.grid_filtros.add_widget(self.btn_limpiar)

        self._actualizar_botones_filtros()
        self.tarjeta.add_widget(self.grid_filtros)

        # ScrollView horizontal solo para encabezados + filas
        self.scroll_tabla = ScrollView(
            do_scroll_x=True,
            do_scroll_y=False,
            bar_width=dp(3),
            scroll_type=["bars", "content"],
            size_hint_y=None,
        )

        self.tabla_scroll = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint=(None, None),
        )
        self.tabla_scroll.bind(
            minimum_width=self.tabla_scroll.setter("width"),
            minimum_height=lambda w, h: (setattr(w, "height", h), setattr(self.scroll_tabla, "height", h + dp(8))),
        )

        self.enc = BoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            size=(TOTAL_ANCHO_TABLA + dp(16), dp(34)),
            padding=[dp(8), 0, dp(8), 0],
        )
        self.enc.bind(pos=lambda w, *a: self._redibujar_enc(w), size=lambda w, *a: self._redibujar_enc(w))
        self.celdas_enc = [
            self._crear_celda_enc("FECHA", ANCHO_COL["fecha"]),
            self._crear_celda_enc("DESCRIPCIÓN", ANCHO_COL["descripcion"]),
            self._crear_celda_enc("CATEGORÍA", ANCHO_COL["categoria"]),
            self._crear_celda_enc("MÉTODO", ANCHO_COL["metodo"]),
            self._crear_celda_enc("MONTO", ANCHO_COL["monto"], alineacion="right"),
            self._crear_celda_enc("ACCIONES", ANCHO_COL["acciones"], alineacion="center"),
        ]
        for c in self.celdas_enc:
            self.enc.add_widget(c)
        self._redibujar_enc(self.enc)
        self.tabla_scroll.add_widget(self.enc)

        self.caja_filas = BoxLayout(orientation="vertical", spacing=dp(2), size_hint=(None, None))
        self.caja_filas.bind(
            minimum_width=self.caja_filas.setter("width"),
            minimum_height=self.caja_filas.setter("height"),
        )
        self.tabla_scroll.add_widget(self.caja_filas)
        self.scroll_tabla.add_widget(self.tabla_scroll)
        self.tarjeta.add_widget(self.scroll_tabla)

        # Paginación fija fuera del ScrollView horizontal
        self.paginacion = FilaPaginacion(
            unidad="ingresos",
            tamano=TAMANO_PAGINA,
            al_cambiar=self._al_cambiar_pagina,
            tam_boton=dp(28),
            alto=dp(36),
            padding=[dp(4), dp(6), dp(4), 0],
        )
        self._cargar_filas()
        self.tarjeta.add_widget(self.paginacion)

        contenedor.add_widget(self.tarjeta)
        self.add_widget(contenedor)
        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()

    def _actualizar_responsive(self, *args):
        es_movil = Window.width < dp(700)
        if es_movil:
            self.fila_kpi.cols = 2
            self.fila_kpi.height = dp(245)
            self.grid_filtros.cols = 2
        else:
            self.fila_kpi.cols = 3
            self.fila_kpi.height = dp(120)
            self.grid_filtros.cols = 4

    def _crear_celda_enc(self, texto, ancho_dp, alineacion="left"):
        lbl = Label(
            text=texto,
            font_size=sp(10),
            bold=True,
            color=tema.texto_atenuado,
            size_hint_x=None,
            width=ancho_dp,
            halign=alineacion,
            valign="middle",
        )
        lbl.bind(size=lbl.setter("text_size"))
        tema.bind(texto_atenuado=lambda *a, l=lbl: setattr(l, "color", tema.texto_atenuado))
        return lbl

    def _crear_celda_fila(self, texto, ancho_dp, color=None, alineacion="left", markup=False):
        lbl = Label(
            text=texto,
            markup=markup,
            font_size=sp(11.5),
            color=color if color is not None else tema.texto_secundario,
            size_hint_x=None,
            width=ancho_dp,
            halign=alineacion,
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        lbl.bind(size=lbl.setter("text_size"))
        return lbl

    def _crear_boton_filtro(self):
        b = Button(
            text="",
            markup=True,
            font_size=sp(11),
            color=tema.texto_secundario,
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=dp(38),
        )
        b.filtro_activo = False
        b.bind(pos=lambda w, *a: self._redibujar_btn_filtro(w), size=lambda w, *a: self._redibujar_btn_filtro(w))
        return b

    def _redibujar_btn_filtro(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if getattr(w, "filtro_activo", False):
                Color(*tema.fondo_resaltado)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(8)])
                Color(*tema.primario)
            else:
                Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _redibujar_btn_contorno(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == "down":
                Color(*tema.fondo_sutil)
            else:
                Color(0, 0, 0, 0)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(8)])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _redibujar_enc(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_sutil)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(6)])

    # ------------------------------------------------------------------ filtros
    def _actualizar_botones_filtros(self):
        estados = [
            (self.btn_mes, nombre_mes(self.filtro_mes) if self.filtro_mes else ETIQUETA_MES, self.filtro_mes is not None),
            (self.btn_cat, self.filtro_categoria or ETIQUETA_CATEGORIA, self.filtro_categoria is not None),
            (self.btn_met, self.filtro_metodo or ETIQUETA_METODO, self.filtro_metodo is not None),
        ]
        for b, etiqueta, activo in estados:
            b.filtro_activo = activo
            b.text = con_icono(etiqueta, "chevron-down", derecha=True)
            b.bold = activo
            b.color = tema.primario if activo else tema.texto_secundario
            self._redibujar_btn_filtro(b)

    def _opciones_unicas(self, base, campo):
        vistos = list(base)
        for i in estado.ingresos:
            if i[campo] not in vistos:
                vistos.append(i[campo])
        return vistos

    def _abrir_menu_mes(self):
        meses = meses_disponibles([i["fecha"] for i in estado.ingresos])
        opciones = [(None, "Todos los meses")] + [(m, etiqueta_mes_menu(m)) for m in meses]
        abrir_menu(self.btn_mes, opciones, self.filtro_mes, self._elegir_mes, ancho=dp(230))

    def _abrir_menu_categoria(self):
        opciones = [(None, "Todas las categorías")] + [(c, c) for c in self._opciones_unicas(CATEGORIAS_INGRESO, "categoria")]
        abrir_menu(self.btn_cat, opciones, self.filtro_categoria, self._elegir_categoria, ancho=dp(210))

    def _abrir_menu_metodo(self):
        opciones = [(None, "Todos los métodos")] + [(m, m) for m in self._opciones_unicas(METODOS_INGRESO, "metodo")]
        abrir_menu(self.btn_met, opciones, self.filtro_metodo, self._elegir_metodo, ancho=dp(210))

    def _elegir_mes(self, valor):
        self.filtro_mes = valor
        self._aplicar_filtros()

    def _elegir_categoria(self, valor):
        self.filtro_categoria = valor
        self._aplicar_filtros()

    def _elegir_metodo(self, valor):
        self.filtro_metodo = valor
        self._aplicar_filtros()

    def _aplicar_filtros(self):
        self.pagina = 1
        self._actualizar_botones_filtros()
        self._cargar_filas()

    def _registros_filtrados(self):
        q = self.filtro_busqueda.lower()
        resultado = []
        for i in estado.ingresos:
            if q and q not in i["descripcion"].lower() and q not in i["categoria"].lower():
                continue
            if self.filtro_categoria is not None and i["categoria"] != self.filtro_categoria:
                continue
            if self.filtro_metodo is not None and i["metodo"] != self.filtro_metodo:
                continue
            if self.filtro_mes is not None and mes_de(i["fecha"]) != self.filtro_mes:
                continue
            resultado.append(i)
        return sorted(resultado, key=lambda r: fecha_orden(r["fecha"]), reverse=True)

    # -------------------------------------------------------------------- tabla
    def _cargar_filas(self):
        self.caja_filas.clear_widgets()
        if estado.cargando:
            self.caja_filas.add_widget(
                Label(
                    text="Cargando...",
                    font_size=sp(12.5),
                    color=tema.texto_atenuado,
                    size_hint=(None, None),
                    size=(TOTAL_ANCHO_TABLA + dp(16), dp(60)),
                )
            )
            return

        filtrados = self._registros_filtrados()
        total = len(filtrados)
        self.pagina = min(self.pagina, max(1, math.ceil(total / TAMANO_PAGINA)))
        inicio = (self.pagina - 1) * TAMANO_PAGINA
        visibles = filtrados[inicio:inicio + TAMANO_PAGINA]

        if not visibles:
            self.caja_filas.add_widget(
                Label(
                    text="No hay ingresos que coincidan con los filtros.",
                    font_size=sp(12.5),
                    color=tema.texto_atenuado,
                    size_hint=(None, None),
                    size=(TOTAL_ANCHO_TABLA + dp(16), dp(60)),
                )
            )

        for item in visibles:
            fila = BoxLayout(
                orientation="horizontal",
                size_hint=(None, None),
                size=(TOTAL_ANCHO_TABLA + dp(16), dp(44)),
                padding=[dp(8), 0, dp(8), 0],
            )
            fila.bind(pos=lambda w, *a: self._redibujar_linea_fila(w), size=lambda w, *a: self._redibujar_linea_fila(w))

            fila.add_widget(self._crear_celda_fila(str(item["fecha"]), ANCHO_COL["fecha"], color=tema.texto_atenuado))
            fila.add_widget(self._crear_celda_fila(f"[b]{item['descripcion']}[/b]", ANCHO_COL["descripcion"], color=tema.texto_principal, markup=True))
            fila.add_widget(self._crear_celda_fila(str(item["categoria"]), ANCHO_COL["categoria"], color=tema.texto_secundario))
            fila.add_widget(self._crear_celda_fila(str(item["metodo"]), ANCHO_COL["metodo"], color=tema.texto_secundario))
            fila.add_widget(self._crear_celda_fila(f"[b]$ {item['monto']:,.2f}[/b]", ANCHO_COL["monto"], color=tema.texto_principal, alineacion="right", markup=True))

            acc = crear_acciones(
                lambda it=item: self._abrir_editar(it),
                lambda it=item: self._confirmar_eliminar(it),
                size_hint_x=None,
                tam_fuente=sp(15),
            )
            acc.width = ANCHO_COL["acciones"]
            acc.spacing = dp(10)
            fila.add_widget(acc)

            self._redibujar_linea_fila(fila)
            self.caja_filas.add_widget(fila)

        self.paginacion.actualizar(total, self.pagina)

    def _redibujar_linea_fila(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.borde_claro)
            Line(points=[w.x, w.y, w.x + w.width, w.y], width=1)

    def _abrir_editar(self, item):
        ModalEditarIngreso(item).open()

    def _confirmar_eliminar(self, item):
        ModalConfirmar(
            "Eliminar ingreso",
            "¿Seguro que quieres eliminar este registro? Esta acción no se puede deshacer.",
            al_confirmar=lambda: self._eliminar(item),
        ).open()

    def _eliminar(self, item):
        estado.eliminar_ingreso(item["id"])
        mostrar_aviso("Ingreso eliminado")

    def _al_cambiar_pagina(self, pagina):
        self.pagina = pagina
        self._cargar_filas()

    def _al_buscar(self, instance, value):
        self.filtro_busqueda = value.strip()
        self.pagina = 1
        self._cargar_filas()

    def _limpiar_filtros(self):
        self.filtro_busqueda = ""
        self.filtro_mes = None
        self.filtro_categoria = None
        self.filtro_metodo = None
        self.pagina = 1
        self.in_buscar.text = ""
        self._actualizar_botones_filtros()
        self._cargar_filas()

    def _actualizar_kpis(self, *args):
        self.tarjeta1.actualizar_valor(f"$ {estado.total_ingresado:,.2f}")
        self.tarjeta1.badge.etiqueta.text = texto_variacion(estado.variacion_ingresos())
        self.tarjeta3.badge.etiqueta.text = texto_ahorro(estado.ahorro_mes())
        self.tarjeta2.actualizar_valor(f"$ {estado.calcular_ingreso_promedio():,.2f}")
        self.tarjeta3.actualizar_valor(f"$ {estado.ingreso_mes_actual:,.2f}")

    def refrescar_tabla(self, *args):
        self._actualizar_kpis()
        self._cargar_filas()

    def actualizar_tema(self, *args):
        self.tarjeta1.actualizar_tema()
        self.tarjeta2.actualizar_tema()
        self.tarjeta3.actualizar_tema()
        self.lbl_t.color = tema.texto_principal
        self.in_buscar._al_cambiar_tema()
        self._actualizar_botones_filtros()
        self._redibujar_btn_contorno(self.btn_limpiar)
        self.btn_limpiar.color = tema.texto_atenuado
        self._redibujar_enc(self.enc)
        for c in self.celdas_enc:
            c.color = tema.texto_atenuado
        self.paginacion.actualizar_tema()
        self._cargar_filas()