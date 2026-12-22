"""
CENTS - Pantalla de Inversiones
Tablas de Renta Fija y Renta Variable con scroll horizontal, tasas, plazos, cantidades, comisiones y costos.
Los filtros (mes, entidad/broker y monto) y la búsqueda se aplican a las dos tablas; cada tabla
tiene su propia paginación fija fuera del scroll horizontal.
"""

import math
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from tema import tema
from estado_app import estado
from iconos import con_icono
from utilidades import mes_de, nombre_mes, etiqueta_mes_menu, meses_disponibles, fecha_orden
from componentes.tarjetas import TarjetaBase, EntradaTexto, BotonPrimario
from componentes.menu_filtro import abrir_menu
from componentes.paginacion import FilaPaginacion
from componentes.modales_edicion import (
    ModalEditarInversionFija,
    ModalEditarInversionVariable,
    ModalNuevaInversionFija,
    ModalNuevaInversionVariable,
)
from componentes.acciones import crear_acciones
from componentes.dialogos import ModalConfirmar
from componentes.avisos import mostrar_aviso
from exportar_pdf import exportar_inversiones, ReportlabNoInstalado
from i18n import simbolo, a_moneda

TAMANO_PAGINA = 5
ETIQUETA_MES = "Este mes"
ETIQUETA_ENTIDAD = "Entidad"
ETIQUETA_MONTO = "Monto"

# (mínimo, máximo) -> texto. El máximo no se incluye; None = sin tope.
RANGOS_MONTO = [
    ((0, 100), "Menos de {s}100"),
    ((100, 500), "{s}100 – {s}500"),
    ((500, 1000), "{s}500 – {s}1,000"),
    ((1000, None), "Más de {s}1,000"),
]

# Anchos fijos exactos en dp() para cada tabla
ANCHO_RF = {
    "fecha": dp(85),
    "descripcion": dp(150),
    "entidad": dp(135),
    "tasa": dp(65),
    "dias": dp(60),
    "comision": dp(85),
    "monto": dp(95),
    "acciones": dp(90),
}
TOTAL_ANCHO_RF = sum(ANCHO_RF.values())  # ~dp(765)

ANCHO_RV = {
    "fecha": dp(85),
    "accion": dp(140),
    "broker": dp(90),
    "cant_precio": dp(90),
    "comision": dp(85),
    "total": dp(95),
    "acciones": dp(90),
}
TOTAL_ANCHO_RV = sum(ANCHO_RV.values())  # ~dp(675) + padding/spacing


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


class VistaInversiones(ScrollView):
    def __init__(self, **kwargs):
        super().__init__(
            do_scroll_x=False,
            do_scroll_y=True,
            bar_width=dp(10),
            bar_margin=dp(2),
            scroll_type=["bars", "content"],
            bar_color=[0.23, 0.51, 0.96, 0.85],          # Azul visible
            bar_inactive_color=[0.55, 0.60, 0.68, 0.45], # Gris visible
            scroll_wheel_distance=dp(55),                # Rueda del mouse más ágil
            **kwargs,
        )
        self.filtro_busqueda = ""
        self.filtro_mes = None
        self.filtro_entidad = None
        self.filtro_monto = None
        self.pagina_f = 1
        self.pagina_v = 1
        self._construir_ui()
        estado.bind(
            inversiones_renta_fija=self.refrescar_tablas,
            inversiones_renta_variable=self.refrescar_tablas,
            cargando=self.refrescar_tablas,
        )

    def _construir_ui(self):
        contenedor = BoxLayout(
            orientation="vertical",
            spacing=dp(14),
            padding=[dp(14), dp(14), dp(14), dp(48)],  # Espacio extra abajo
            size_hint_y=None,
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        # 1. Barra de Filtros y Exportar (2x2 en móvil, 1 fila en escritorio)
        self.in_buscar = EntradaTexto(text="", hint_text="Buscar inversión o descripción...", size_hint_x=1, size_hint_y=None, height=dp(40))
        self.in_buscar.bind(text=self._al_buscar)

        self.btn_mes = self._crear_boton_filtro()
        self.btn_ent = self._crear_boton_filtro()
        self.btn_mon = self._crear_boton_filtro()
        self.btn_mes.bind(on_release=lambda *a: self._abrir_menu_mes())
        self.btn_ent.bind(on_release=lambda *a: self._abrir_menu_entidad())
        self.btn_mon.bind(on_release=lambda *a: self._abrir_menu_monto())
        self.botones_filtros = [self.btn_mes, self.btn_ent, self.btn_mon]
        self._actualizar_botones_filtros()

        self.btn_limpiar = Button(
            text="Limpiar filtros",
            font_size=sp(12),
            color=tema.texto_atenuado,
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=dp(38),
        )
        self.btn_limpiar.bind(on_release=lambda *a: self._limpiar_filtros())

        self.btn_exportar = Button(
            text=con_icono("Exportar historial", "tray-arrow-down"),
            markup=True,
            font_size=sp(12.5),
            bold=True,
            color=tema.texto_principal,
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=dp(40),
        )
        self.btn_exportar.bind(
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            size=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_exportar.bind(on_release=lambda *a: self._exportar())

        # Contenedor adaptable para los filtros
        self.barra_filtros = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        self.barra_filtros.bind(minimum_height=self.barra_filtros.setter("height"))

        self.grid_filtros = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        self.grid_filtros.bind(minimum_height=self.grid_filtros.setter("height"))

        contenedor.add_widget(self.barra_filtros)

        # 2. Tabla 1: Renta Fija
        self.tarjeta_fija = TarjetaBase(
            orientation="vertical",
            padding=dp(14),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta_fija.bind(minimum_height=self.tarjeta_fija.setter("height"))

        # Cabecera limpia en 2 filas
        cab_rf = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        cab_rf.bind(minimum_height=cab_rf.setter("height"))

        fila_rf_1 = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None)
        fila_rf_1.bind(minimum_height=fila_rf_1.setter("height"))
        self.lbl_rf = _auto_label("Renta Fija", tam_sp=15, color=tema.texto_principal, bold=True)
        fila_rf_1.add_widget(self.lbl_rf)

        self.lbl_conteo_rf = Label(
            text="",
            font_size=sp(11),
            color=tema.texto_atenuado,
            size_hint=(None, None),
            size=(dp(120), dp(22)),
            halign="right",
            valign="middle",
            shorten=True,
        )
        self.lbl_conteo_rf.bind(size=self.lbl_conteo_rf.setter("text_size"))
        fila_rf_1.add_widget(self.lbl_conteo_rf)
        cab_rf.add_widget(fila_rf_1)

        self.btn_agregar_rf = BotonPrimario(
            text="+ Agregar Renta Fija",
            size_hint=(1, None),
            height=dp(40),
        )
        self.btn_agregar_rf.font_size = sp(12)
        self.btn_agregar_rf.bind(on_release=lambda *a: ModalNuevaInversionFija().open())
        cab_rf.add_widget(self.btn_agregar_rf)
        self.tarjeta_fija.add_widget(cab_rf)

        # ScrollView horizontal solo para encabezados + filas de Renta Fija
        self.scroll_rf = ScrollView(
            do_scroll_x=True,
            do_scroll_y=False,
            bar_width=dp(4),
            scroll_type=["bars", "content"],
            size_hint_y=None,
        )
        self.interno_rf = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint=(None, None),
        )
        self.interno_rf.bind(
            minimum_width=self.interno_rf.setter("width"),
            minimum_height=lambda w, h: (setattr(w, "height", h), setattr(self.scroll_rf, "height", h + dp(8))),
        )

        self.enc_f = BoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            size=(TOTAL_ANCHO_RF + dp(16), dp(34)),
            padding=[dp(8), 0, dp(8), 0],
        )
        self.enc_f.bind(pos=lambda w, *a: self._redibujar_enc(w), size=lambda w, *a: self._redibujar_enc(w))
        self.celdas_enc_f = [
            self._crear_celda_enc("FECHA", ANCHO_RF["fecha"]),
            self._crear_celda_enc("DESCRIPCIÓN", ANCHO_RF["descripcion"]),
            self._crear_celda_enc("ENTIDAD", ANCHO_RF["entidad"]),
            self._crear_celda_enc("TASA", ANCHO_RF["tasa"]),
            self._crear_celda_enc("DÍAS", ANCHO_RF["dias"]),
            self._crear_celda_enc("COMISIÓN", ANCHO_RF["comision"], alineacion="right"),
            self._crear_celda_enc("MONTO", ANCHO_RF["monto"], alineacion="right"),
            self._crear_celda_enc("ACCIONES", ANCHO_RF["acciones"], alineacion="center"),
        ]
        for c in self.celdas_enc_f:
            self.enc_f.add_widget(c)
        self.interno_rf.add_widget(self.enc_f)

        self.caja_filas_fija = BoxLayout(orientation="vertical", spacing=dp(2), size_hint=(None, None))
        self.caja_filas_fija.bind(
            minimum_height=self.caja_filas_fija.setter("height"),
            minimum_width=self.caja_filas_fija.setter("width"),
        )
        self.interno_rf.add_widget(self.caja_filas_fija)
        self.scroll_rf.add_widget(self.interno_rf)
        self.tarjeta_fija.add_widget(self.scroll_rf)

        # Paginación fija fuera del ScrollView horizontal
        self.pag_f = FilaPaginacion(
            unidad="movimientos",
            tamano=TAMANO_PAGINA,
            al_cambiar=self._al_cambiar_pagina_f,
            tam_boton=dp(26),
            alto=dp(34),
            padding=[dp(4), dp(6), dp(4), 0],
        )
        self._cargar_filas_fija()
        self.tarjeta_fija.add_widget(self.pag_f)
        contenedor.add_widget(self.tarjeta_fija)

        # 3. Tabla 2: Renta Variable
        self.tarjeta_var = TarjetaBase(
            orientation="vertical",
            padding=dp(14),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta_var.bind(minimum_height=self.tarjeta_var.setter("height"))

        # Cabecera limpia en 2 filas
        cab_rv = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        cab_rv.bind(minimum_height=cab_rv.setter("height"))

        fila_rv_1 = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None)
        fila_rv_1.bind(minimum_height=fila_rv_1.setter("height"))
        self.lbl_rv = _auto_label("Renta Variable", tam_sp=15, color=tema.texto_principal, bold=True)
        fila_rv_1.add_widget(self.lbl_rv)

        self.lbl_conteo_rv = Label(
            text="",
            font_size=sp(11),
            color=tema.texto_atenuado,
            size_hint=(None, None),
            size=(dp(120), dp(22)),
            halign="right",
            valign="middle",
            shorten=True,
        )
        self.lbl_conteo_rv.bind(size=self.lbl_conteo_rv.setter("text_size"))
        fila_rv_1.add_widget(self.lbl_conteo_rv)
        cab_rv.add_widget(fila_rv_1)

        self.btn_agregar_rv = BotonPrimario(
            text="+ Agregar Renta Variable",
            size_hint=(1, None),
            height=dp(40),
        )
        self.btn_agregar_rv.font_size = sp(12)
        self.btn_agregar_rv.bind(on_release=lambda *a: ModalNuevaInversionVariable().open())
        cab_rv.add_widget(self.btn_agregar_rv)
        self.tarjeta_var.add_widget(cab_rv)

        # ScrollView horizontal solo para encabezados + filas de Renta Variable
        self.scroll_rv = ScrollView(
            do_scroll_x=True,
            do_scroll_y=False,
            bar_width=dp(4),
            scroll_type=["bars", "content"],
            size_hint_y=None,
        )
        self.interno_rv = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint=(None, None),
        )
        self.interno_rv.bind(
            minimum_width=self.interno_rv.setter("width"),
            minimum_height=lambda w, h: (setattr(w, "height", h), setattr(self.scroll_rv, "height", h + dp(8))),
        )

        self.enc_v = BoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            size=(TOTAL_ANCHO_RV + dp(16), dp(34)),
            padding=[dp(8), 0, dp(8), 0],
        )
        self.enc_v.bind(pos=lambda w, *a: self._redibujar_enc(w), size=lambda w, *a: self._redibujar_enc(w))
        self.celdas_enc_v = [
            self._crear_celda_enc("FECHA", ANCHO_RV["fecha"]),
            self._crear_celda_enc("ACCIÓN", ANCHO_RV["accion"]),
            self._crear_celda_enc("BROKER", ANCHO_RV["broker"]),
            self._crear_celda_enc("CANT./PRECIO", ANCHO_RV["cant_precio"]),
            self._crear_celda_enc("COMISIÓN", ANCHO_RV["comision"], alineacion="right"),
            self._crear_celda_enc("TOTAL", ANCHO_RV["total"], alineacion="right"),
            self._crear_celda_enc("ACCIONES", ANCHO_RV["acciones"], alineacion="center"),
        ]
        for c in self.celdas_enc_v:
            self.enc_v.add_widget(c)
        self.interno_rv.add_widget(self.enc_v)

        self.caja_filas_var = BoxLayout(orientation="vertical", spacing=dp(2), size_hint=(None, None))
        self.caja_filas_var.bind(
            minimum_height=self.caja_filas_var.setter("height"),
            minimum_width=self.caja_filas_var.setter("width"),
        )
        self.interno_rv.add_widget(self.caja_filas_var)
        self.scroll_rv.add_widget(self.interno_rv)
        self.tarjeta_var.add_widget(self.scroll_rv)

        # Paginación fija fuera del ScrollView horizontal
        self.pag_v = FilaPaginacion(
            unidad="movimientos",
            tamano=TAMANO_PAGINA,
            al_cambiar=self._al_cambiar_pagina_v,
            tam_boton=dp(26),
            alto=dp(34),
            padding=[dp(4), dp(6), dp(4), 0],
        )
        self._cargar_filas_var()
        self.tarjeta_var.add_widget(self.pag_v)
        contenedor.add_widget(self.tarjeta_var)

        self.add_widget(contenedor)
        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()

    def _actualizar_responsive(self, *args):
        es_movil = Window.width < dp(700)
        self.barra_filtros.clear_widgets()
        self.grid_filtros.clear_widgets()

        if es_movil:
            self.barra_filtros.orientation = "vertical"
            self.in_buscar.size_hint_x = 1
            self.barra_filtros.add_widget(self.in_buscar)

            # Cuadrícula 2x2: [Este mes | Entidad] / [Monto | Limpiar filtros]
            self.grid_filtros.cols = 2
            for w in (self.btn_mes, self.btn_ent, self.btn_mon, self.btn_limpiar):
                w.size_hint_x = 1
                self.grid_filtros.add_widget(w)
            self.barra_filtros.add_widget(self.grid_filtros)

            # Exportar historial a todo lo ancho debajo
            self.btn_exportar.size_hint_x = 1
            self.barra_filtros.add_widget(self.btn_exportar)
        else:
            self.barra_filtros.orientation = "horizontal"
            self.in_buscar.size_hint_x = 0.35
            self.barra_filtros.add_widget(self.in_buscar)

            for w in (self.btn_mes, self.btn_ent, self.btn_mon):
                w.size_hint_x = None
                self.barra_filtros.add_widget(w)

            self.btn_limpiar.size_hint_x = None
            self.btn_limpiar.width = dp(95)
            self.barra_filtros.add_widget(self.btn_limpiar)

            self.btn_exportar.size_hint_x = None
            self.btn_exportar.width = dp(145)
            self.barra_filtros.add_widget(self.btn_exportar)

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
            font_size=sp(11),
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
            font_size=sp(12),
            color=tema.texto_secundario,
            background_color=[0, 0, 0, 0],
            size_hint=(None, None),
            size=(dp(105), dp(36)),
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
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _redibujar_enc(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_sutil)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(6)])

    # ------------------------------------------------------------------ filtros
    def _texto_monto(self):
        for rango, texto in RANGOS_MONTO:
            if rango == self.filtro_monto:
                return texto.format(s=simbolo())
        return ETIQUETA_MONTO

    def _actualizar_botones_filtros(self):
        estados = [
            (self.btn_mes, nombre_mes(self.filtro_mes) if self.filtro_mes else ETIQUETA_MES, self.filtro_mes is not None, True),
            (self.btn_ent, self.filtro_entidad or ETIQUETA_ENTIDAD, self.filtro_entidad is not None, False),
            (self.btn_mon, self._texto_monto(), self.filtro_monto is not None, False),
        ]
        for b, etiqueta, activo, icono_izquierda in estados:
            b.filtro_activo = activo
            b.text = con_icono(etiqueta, "calendar-month-outline") if icono_izquierda else con_icono(etiqueta, "chevron-down", derecha=True)
            b.bold = activo
            b.color = tema.primario if activo else tema.texto_secundario
            b.texture_update()
            if Window.width >= dp(700):
                b.width = max(dp(105), b.texture_size[0] + dp(34))
            self._redibujar_btn_filtro(b)

    def _abrir_menu_mes(self):
        fechas = [i["fecha"] for i in estado.inversiones_renta_fija] + [i["fecha"] for i in estado.inversiones_renta_variable]
        opciones = [(None, "Todos los meses")] + [(m, etiqueta_mes_menu(m)) for m in meses_disponibles(fechas)]
        abrir_menu(self.btn_mes, opciones, self.filtro_mes, self._elegir_mes, ancho=dp(230))

    def _abrir_menu_entidad(self):
        entidades = {i["entidad"] for i in estado.inversiones_renta_fija} | {i["broker"] for i in estado.inversiones_renta_variable}
        opciones = [(None, "Todas las entidades")] + [(e, e) for e in sorted(entidades, key=str.lower)]
        abrir_menu(self.btn_ent, opciones, self.filtro_entidad, self._elegir_entidad, ancho=dp(240))

    def _abrir_menu_monto(self):
        opciones = [(None, "Cualquier monto")] + [(rango, texto.format(s=simbolo())) for rango, texto in RANGOS_MONTO]
        abrir_menu(self.btn_mon, opciones, self.filtro_monto, self._elegir_monto, ancho=dp(200))

    def _elegir_mes(self, valor):
        self.filtro_mes = valor
        self._aplicar_filtros()

    def _elegir_entidad(self, valor):
        self.filtro_entidad = valor
        self._aplicar_filtros()

    def _elegir_monto(self, valor):
        self.filtro_monto = valor
        self._aplicar_filtros()

    def _aplicar_filtros(self):
        self.pagina_f = 1
        self.pagina_v = 1
        self._actualizar_botones_filtros()
        self._cargar_filas_fija()
        self._cargar_filas_var()

    def _pasa_filtros(self, item, campos_busqueda, entidad):
        q = self.filtro_busqueda.lower()
        if q and not any(q in str(item[c]).lower() for c in campos_busqueda):
            return False
        if self.filtro_mes is not None and mes_de(item["fecha"]) != self.filtro_mes:
            return False
        if self.filtro_entidad is not None and entidad != self.filtro_entidad:
            return False
        if self.filtro_monto is not None:
            minimo, maximo = self.filtro_monto
            monto = a_moneda(item["monto"])
            if monto < minimo or (maximo is not None and monto >= maximo):
                return False
        return True

    def _filtrados_fija(self):
        lista = [i for i in estado.inversiones_renta_fija if self._pasa_filtros(i, ("descripcion", "entidad"), i["entidad"])]
        return sorted(lista, key=lambda r: fecha_orden(r["fecha"]), reverse=True)

    def _filtrados_var(self):
        lista = [i for i in estado.inversiones_renta_variable if self._pasa_filtros(i, ("accion", "broker"), i["broker"])]
        return sorted(lista, key=lambda r: fecha_orden(r["fecha"]), reverse=True)

    # ------------------------------------------------------------------- tablas
    def _cargar_filas_fija(self):
        self.caja_filas_fija.clear_widgets()
        if estado.cargando:
            self.caja_filas_fija.add_widget(
                Label(
                    text="Cargando...",
                    font_size=sp(12),
                    color=tema.texto_atenuado,
                    size_hint=(None, None),
                    size=(TOTAL_ANCHO_RF + dp(16), dp(60)),
                )
            )
            return
        filtrados = self._filtrados_fija()
        total = len(filtrados)
        self.pagina_f = min(self.pagina_f, max(1, math.ceil(total / TAMANO_PAGINA)))
        inicio = (self.pagina_f - 1) * TAMANO_PAGINA
        visibles = filtrados[inicio:inicio + TAMANO_PAGINA]

        if not visibles:
            self.caja_filas_fija.add_widget(
                Label(
                    text="No hay inversiones que coincidan con los filtros.",
                    font_size=sp(12),
                    color=tema.texto_atenuado,
                    size_hint=(None, None),
                    size=(TOTAL_ANCHO_RF + dp(16), dp(60)),
                )
            )

        for item in visibles:
            fila = BoxLayout(
                orientation="horizontal",
                size_hint=(None, None),
                size=(TOTAL_ANCHO_RF + dp(16), dp(42)),
                padding=[dp(8), 0, dp(8), 0],
            )
            fila.bind(pos=lambda w, *a: self._redibujar_linea_fila(w), size=lambda w, *a: self._redibujar_linea_fila(w))

            fila.add_widget(self._crear_celda_fila(str(item["fecha"]), ANCHO_RF["fecha"], color=tema.texto_atenuado))
            fila.add_widget(self._crear_celda_fila(f"[b]{item['descripcion']}[/b]", ANCHO_RF["descripcion"], color=tema.texto_principal, markup=True))
            fila.add_widget(self._crear_celda_fila(str(item["entidad"]), ANCHO_RF["entidad"], color=tema.texto_secundario))
            fila.add_widget(self._crear_celda_fila(str(item["tasa"]), ANCHO_RF["tasa"], color=tema.texto_secundario))
            fila.add_widget(self._crear_celda_fila(str(item["dias"]), ANCHO_RF["dias"], color=tema.texto_secundario))
            fila.add_widget(self._crear_celda_fila(f"$ {item.get('comision', 0.0):,.2f}", ANCHO_RF["comision"], color=tema.texto_secundario, alineacion="right"))
            fila.add_widget(self._crear_celda_fila(f"[b]$ {item['monto']:,.2f}[/b]", ANCHO_RF["monto"], color=tema.texto_principal, alineacion="right", markup=True))

            acc = crear_acciones(
                lambda it=item: ModalEditarInversionFija(it).open(),
                lambda it=item: self._confirmar_eliminar_fija(it),
                size_hint_x=None,
                tam_fuente=sp(15),
            )
            acc.width = ANCHO_RF["acciones"]
            acc.spacing = dp(10)
            fila.add_widget(acc)

            self.caja_filas_fija.add_widget(fila)

        self.lbl_conteo_rf.text = f"{total} movimientos"
        self.pag_f.actualizar(total, self.pagina_f)

    def _cargar_filas_var(self):
        self.caja_filas_var.clear_widgets()
        if estado.cargando:
            self.caja_filas_var.add_widget(
                Label(
                    text="Cargando...",
                    font_size=sp(12),
                    color=tema.texto_atenuado,
                    size_hint=(None, None),
                    size=(TOTAL_ANCHO_RV + dp(16), dp(60)),
                )
            )
            return
        filtrados = self._filtrados_var()
        total = len(filtrados)
        self.pagina_v = min(self.pagina_v, max(1, math.ceil(total / TAMANO_PAGINA)))
        inicio = (self.pagina_v - 1) * TAMANO_PAGINA
        visibles = filtrados[inicio:inicio + TAMANO_PAGINA]

        if not visibles:
            self.caja_filas_var.add_widget(
                Label(
                    text="No hay inversiones que coincidan con los filtros.",
                    font_size=sp(12),
                    color=tema.texto_atenuado,
                    size_hint=(None, None),
                    size=(TOTAL_ANCHO_RV + dp(16), dp(60)),
                )
            )

        for item in visibles:
            fila = BoxLayout(
                orientation="horizontal",
                size_hint=(None, None),
                size=(TOTAL_ANCHO_RV + dp(16), dp(42)),
                padding=[dp(8), 0, dp(8), 0],
            )
            fila.bind(pos=lambda w, *a: self._redibujar_linea_fila(w), size=lambda w, *a: self._redibujar_linea_fila(w))

            cant_precio = f"{item['cantidad']} / ${item['costo']:.2f}"
            fila.add_widget(self._crear_celda_fila(str(item["fecha"]), ANCHO_RV["fecha"], color=tema.texto_atenuado))
            fila.add_widget(self._crear_celda_fila(f"[b]{item['accion']}[/b]", ANCHO_RV["accion"], color=tema.texto_principal, markup=True))
            fila.add_widget(self._crear_celda_fila(str(item["broker"]), ANCHO_RV["broker"], color=tema.texto_secundario))
            fila.add_widget(self._crear_celda_fila(cant_precio, ANCHO_RV["cant_precio"], color=tema.texto_secundario))
            fila.add_widget(self._crear_celda_fila(f"$ {item['comision']:,.2f}", ANCHO_RV["comision"], color=tema.texto_atenuado, alineacion="right"))
            fila.add_widget(self._crear_celda_fila(f"[b]$ {item['costo_total']:,.2f}[/b]", ANCHO_RV["total"], color=tema.texto_principal, alineacion="right", markup=True))

            acc = crear_acciones(
                lambda it=item: ModalEditarInversionVariable(it).open(),
                lambda it=item: self._confirmar_eliminar_var(it),
                size_hint_x=None,
                tam_fuente=sp(15),
            )
            acc.width = ANCHO_RV["acciones"]
            acc.spacing = dp(10)
            fila.add_widget(acc)

            self.caja_filas_var.add_widget(fila)

        self.lbl_conteo_rv.text = f"{total} movimientos"
        self.pag_v.actualizar(total, self.pagina_v)

    def _redibujar_linea_fila(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.borde_claro)
            Line(points=[w.x, w.y, w.x + w.width, w.y], width=1)

    def _confirmar_eliminar_fija(self, item):
        ModalConfirmar(
            "Eliminar inversión",
            "¿Seguro que quieres eliminar este registro? Esta acción no se puede deshacer.",
            al_confirmar=lambda: self._eliminar("fija", item),
        ).open()

    def _confirmar_eliminar_var(self, item):
        ModalConfirmar(
            "Eliminar inversión",
            "¿Seguro que quieres eliminar este registro? Esta acción no se puede deshacer.",
            al_confirmar=lambda: self._eliminar("variable", item),
        ).open()

    def _eliminar(self, tipo, item):
        if tipo == "fija":
            estado.eliminar_inversion_fija(item["id"])
        else:
            estado.eliminar_inversion_variable(item["id"])
        mostrar_aviso("Inversión eliminada")

    def _exportar(self):
        fija, var = self._filtrados_fija(), self._filtrados_var()
        if not fija and not var:
            return mostrar_aviso("No hay registros para exportar.", "error")
        try:
            ruta = exportar_inversiones(fija, var)
        except ReportlabNoInstalado:
            return mostrar_aviso("Instala la librería reportlab para exportar a PDF.", "error")
        except Exception:
            return mostrar_aviso("No se pudo generar el PDF.", "error")
        if ruta:
            mostrar_aviso("PDF guardado correctamente.")

    def _al_cambiar_pagina_f(self, pagina):
        self.pagina_f = pagina
        self._cargar_filas_fija()

    def _al_cambiar_pagina_v(self, pagina):
        self.pagina_v = pagina
        self._cargar_filas_var()

    def _al_buscar(self, instance, value):
        self.filtro_busqueda = value.strip()
        self.pagina_f = 1
        self.pagina_v = 1
        self._cargar_filas_fija()
        self._cargar_filas_var()

    def _limpiar_filtros(self):
        self.filtro_busqueda = ""
        self.filtro_mes = None
        self.filtro_entidad = None
        self.filtro_monto = None
        self.pagina_f = 1
        self.pagina_v = 1
        self.in_buscar.text = ""
        self._actualizar_botones_filtros()
        self._cargar_filas_fija()
        self._cargar_filas_var()

    def refrescar_tablas(self, *args):
        self._cargar_filas_fija()
        self._cargar_filas_var()

    def actualizar_tema(self, *args):
        self.in_buscar._al_cambiar_tema()
        self._actualizar_botones_filtros()
        self.btn_limpiar.color = tema.texto_atenuado
        self._redibujar_btn_contorno(self.btn_exportar)
        self.btn_exportar.color = tema.texto_principal
        self.lbl_rf.color = tema.texto_principal
        self.lbl_conteo_rf.color = tema.texto_atenuado
        self._redibujar_enc(self.enc_f)
        for c in self.celdas_enc_f:
            c.color = tema.texto_atenuado
        self.pag_f.actualizar_tema()
        self.lbl_rv.color = tema.texto_principal
        self.lbl_conteo_rv.color = tema.texto_atenuado
        self._redibujar_enc(self.enc_v)
        for c in self.celdas_enc_v:
            c.color = tema.texto_atenuado
        self.pag_v.actualizar_tema()
        self._cargar_filas_fija()
        self._cargar_filas_var()
        