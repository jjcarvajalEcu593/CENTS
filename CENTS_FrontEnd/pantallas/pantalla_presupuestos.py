"""
CENTS - Pantalla de Presupuestos y Categorías
Tarjetas de límites por categoría con porcentajes y barras de progreso.
"Tus categorías" funciona como filtro de las tarjetas y permite crear categorías nuevas.
"""

from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from tema import tema
from estado_app import estado
from iconos import con_icono
from componentes.tarjetas import TarjetaBase, TarjetaMetrica, TarjetaPresupuestoCategoria
from componentes.modales import ModalNuevoPresupuesto
from componentes.dialogos import ModalConfirmar
from componentes.avisos import mostrar_aviso
from componentes.modales_edicion import ModalNuevaCategoria, ModalEditarLimites


def _auto_label(texto, tam_sp=12, color=None, bold=False, markup=False, halign="left", valign="top", padding=(0, 0)):
    """Label obligatorio: size_hint_y=None, height=texture_size[1], text_size=(width, None)."""
    lbl = Label(
        text=f"[b]{texto}[/b]" if (bold and not markup) else texto,
        markup=(bold or markup),
        font_size=sp(tam_sp),
        color=color if color is not None else tema.texto_principal,
        halign=halign,
        valign=valign,
        padding=padding,
        size_hint_y=None,
    )
    lbl.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
    lbl.bind(texture_size=lambda w, ts: setattr(w, "height", ts[1]))
    return lbl


class ContenedorFlujo(BoxLayout):
    """Acomoda chips de izquierda a derecha y salta de línea cuando ya no caben."""
    def __init__(self, espaciado=dp(8), alto_item=dp(32), **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, spacing=espaciado, **kwargs)
        self._espaciado = espaciado
        self._alto_item = alto_item
        self._items = []
        self.bind(minimum_height=self.setter("height"))
        self.bind(width=lambda *a: self._reflujo())

    def establecer(self, items):
        self._items = list(items)
        self._reflujo()

    def _reflujo(self):
        for it in self._items:
            if it.parent is not None:
                it.parent.remove_widget(it)
        self.clear_widgets()
        fila = None
        usado = 0
        for it in self._items:
            if fila is None or (usado > 0 and usado + it.width > self.width):
                fila = BoxLayout(
                    orientation="horizontal",
                    spacing=self._espaciado,
                    size_hint_y=None,
                    height=self._alto_item,
                )
                self.add_widget(fila)
                usado = 0
            fila.add_widget(it)
            usado += it.width + self._espaciado


class VistaPresupuestos(ScrollView):
    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.categoria_filtro = None
        self._fila_acciones_cat = None
        self._construir_ui()
        estado.bind(
            presupuestos=self.refrescar_grid,
            categorias=self.refrescar_chips,
            presupuesto_total=self._actualizar_kpis,
            total_gastado=self._actualizar_kpis,
        )

    def _construir_ui(self):
        contenedor = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            padding=dp(14),
            size_hint_y=None,
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        # 1. Fila de acciones (sin subtítulo duplicado)
        fila_acciones = BoxLayout(
            orientation="horizontal",
            spacing=dp(8),
            size_hint_y=None,
            height=dp(42),
        )

        self.btn_editar = Button(
            text="Editar límites",
            font_size=sp(11.5),
            bold=True,
            color=tema.texto_principal,
            background_color=[0, 0, 0, 0],
            size_hint=(0.48, None),
            height=dp(40),
        )
        self.btn_editar.bind(
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            size=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_editar.bind(on_release=lambda *a: self.abrir_modal_editar_limites())
        fila_acciones.add_widget(self.btn_editar)

        self.btn_nuevo = Button(
            text=con_icono("Nuevo presupuesto", "plus-circle-outline"),
            markup=True,
            font_size=sp(11.5),
            bold=True,
            color=[1, 1, 1, 1],
            background_color=[0, 0, 0, 0],
            size_hint=(0.52, None),
            height=dp(40),
        )
        self.btn_nuevo.efecto_sobre_primario = True
        self.btn_nuevo.bind(
            pos=lambda w, *a: self._redibujar_btn_primario(w),
            size=lambda w, *a: self._redibujar_btn_primario(w),
        )
        self.btn_nuevo.bind(on_release=lambda *a: self.abrir_modal_nuevo_presupuesto())
        fila_acciones.add_widget(self.btn_nuevo)

        contenedor.add_widget(fila_acciones)

        # 2. Tres Tarjetas de Resumen
        self.fila_kpi = fila_kpi = GridLayout(cols=3, spacing=dp(12), size_hint_y=None, height=dp(120))

        self.tarjeta_total = TarjetaMetrica(
            titulo="Presupuesto mensual total",
            valor=f"$ {estado.presupuesto_total:,.2f}",
        )
        pct = int((estado.total_gastado / estado.presupuesto_total) * 100) if estado.presupuesto_total > 0 else 0
        self.tarjeta_gastado = TarjetaMetrica(
            titulo="Gastado",
            valor=f"$ {estado.total_gastado:,.2f}",
            texto_badge=f"{pct}% utilizado",
            es_positivo=False,
        )
        self.tarjeta_disp = TarjetaMetrica(
            titulo="Disponible",
            valor=f"$ {estado.presupuesto_total - estado.total_gastado:,.2f}",
        )

        fila_kpi.add_widget(self.tarjeta_total)
        fila_kpi.add_widget(self.tarjeta_gastado)
        fila_kpi.add_widget(self.tarjeta_disp)
        contenedor.add_widget(fila_kpi)

        # 3. Sección: Límites por categoría (con espacio superior/inferior garantizado)
        self.lbl_sec1 = _auto_label(
            "Límites por categoría",
            tam_sp=16,
            color=tema.texto_principal,
            bold=True,
        )
        caja_sec1 = BoxLayout(
            orientation="vertical",
            padding=[0, dp(14), 0, dp(6)],
            size_hint_y=None,
        )
        caja_sec1.bind(minimum_height=caja_sec1.setter("height"))
        caja_sec1.add_widget(self.lbl_sec1)
        contenedor.add_widget(caja_sec1)

        self.cuadricula = GridLayout(cols=3, spacing=dp(12), size_hint_y=None)
        self.cuadricula.bind(minimum_height=self.cuadricula.setter("height"))
        self._cargar_cuadricula()
        contenedor.add_widget(self.cuadricula)

        # 4. Sección: Tus categorías
        self.tarjeta_cat = TarjetaBase(
            orientation="vertical",
            padding=dp(14),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta_cat.bind(minimum_height=self.tarjeta_cat.setter("height"))

        self.lbl_c_tit = _auto_label("Tus categorías", tam_sp=15, color=tema.texto_principal, bold=True)
        self.lbl_c_sub = _auto_label(
            "Organiza tus gastos con categorías personalizadas.",
            tam_sp=12,
            color=tema.texto_atenuado,
        )
        self.tarjeta_cat.add_widget(self.lbl_c_tit)
        self.tarjeta_cat.add_widget(self.lbl_c_sub)

        # Chips con salto de línea limpio
        self.fila_chips = ContenedorFlujo(espaciado=dp(8), alto_item=dp(32))
        self.tarjeta_cat.add_widget(self.fila_chips)

        # Botón "+ Nueva categoría" en su propia fila debajo de los chips
        self.btn_nueva_cat = Button(
            text=con_icono("Nueva categoría", "plus-circle-outline"),
            markup=True,
            font_size=sp(12),
            bold=True,
            color=tema.primario,
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=dp(38),
        )
        self.btn_nueva_cat.efecto_radio = dp(8)
        self.btn_nueva_cat.bind(
            pos=lambda w, *a: self._redibujar_btn_nueva_cat(w),
            size=lambda w, *a: self._redibujar_btn_nueva_cat(w),
        )
        self.btn_nueva_cat.bind(on_release=lambda *a: self.abrir_modal_nueva_categoria())
        self.tarjeta_cat.add_widget(self.btn_nueva_cat)

        self._cargar_chips()
        contenedor.add_widget(self.tarjeta_cat)

        self.add_widget(contenedor)
        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()

    def _actualizar_responsive(self, *args):
        es_movil = Window.width < dp(700)
        if es_movil:
            self.fila_kpi.cols = 1
            self.fila_kpi.height = dp(350)
            self.cuadricula.cols = 1
        else:
            self.fila_kpi.cols = 3
            self.fila_kpi.height = dp(120)
            self.cuadricula.cols = 3

    def _cargar_cuadricula(self):
        self.cuadricula.clear_widgets()
        if self.categoria_filtro is None:
            lista = list(estado.presupuestos)
        else:
            lista = [p for p in estado.presupuestos if p["categoria"].lower() == self.categoria_filtro.lower()]

        if not lista:
            vacia = TarjetaBase(orientation="vertical", padding=dp(16), size_hint_y=None)
            vacia.bind(minimum_height=vacia.setter("height"))
            lbl = _auto_label(
                f"Aún no hay un presupuesto para «{self.categoria_filtro}».\nCrea uno con «Nuevo presupuesto».",
                tam_sp=12,
                color=tema.texto_atenuado,
                valign="middle",
            )
            vacia.add_widget(lbl)
            self.cuadricula.add_widget(vacia)
            return

        for p in lista:
            tarjeta = TarjetaPresupuestoCategoria(
                nombre_categoria=p["categoria"],
                gastado=p["gastado"],
                limite=p["limite"],
                porcentaje=p["porcentaje"],
                estado=p["estado"],
                color=p["color"],
                size_hint_y=None,
                height=dp(135),
            )
            self.cuadricula.add_widget(tarjeta)

    def _redibujar_btn_contorno(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _redibujar_btn_primario(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.primario)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(8)])

    def _redibujar_btn_nueva_cat(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_sutil)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(8)])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _redibujar_chip(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if getattr(w, "activo_chip", False):
                Color(*tema.primario)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(16)])
            else:
                Color(*tema.fondo_sutil)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(16)])
                Color(*tema.borde)
                Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(16)), width=1)

    def _cargar_chips(self):
        items = []
        for cat in estado.categorias:
            activo = self.categoria_filtro is not None and cat.lower() == self.categoria_filtro.lower()
            chip = Button(
                text=cat,
                font_size=sp(12),
                bold=activo,
                color=[1, 1, 1, 1] if activo else tema.texto_secundario,
                background_color=[0, 0, 0, 0],
                size_hint=(None, None),
                height=dp(32),
            )
            chip.activo_chip = activo
            chip.efecto_radio = dp(16)
            chip.efecto_sobre_primario = activo
            chip.texture_update()
            chip.width = chip.texture_size[0] + dp(28)
            chip.bind(pos=lambda w, *a: self._redibujar_chip(w), size=lambda w, *a: self._redibujar_chip(w))
            chip.bind(on_release=lambda w, c=cat: self._elegir_categoria(c))
            self._redibujar_chip(chip)
            items.append(chip)

        self.fila_chips.establecer(items)

        # Acciones de la categoría elegida: quitar su presupuesto o eliminarla
        if self._fila_acciones_cat is not None:
            self.tarjeta_cat.remove_widget(self._fila_acciones_cat)
            self._fila_acciones_cat = None

        if self.categoria_filtro is not None:
            fila = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(36))
            if estado.existe_presupuesto(self.categoria_filtro):
                fila.add_widget(
                    self._boton_accion_cat("Quitar presupuesto", "close-circle-outline", self._confirmar_quitar_presupuesto)
                )
            fila.add_widget(
                self._boton_accion_cat("Eliminar categoría", "trash-can-outline", self._confirmar_eliminar_categoria)
            )
            self.tarjeta_cat.add_widget(fila)
            self._fila_acciones_cat = fila

        if self.categoria_filtro is None:
            self.lbl_c_sub.text = "Organiza tus gastos con categorías personalizadas."
        else:
            self.lbl_c_sub.text = f"Mostrando solo «{self.categoria_filtro}». Toca la categoría otra vez para ver todas."

    def _boton_accion_cat(self, texto, icono, callback):
        b = Button(
            text=con_icono(texto, icono),
            markup=True,
            font_size=sp(11.5),
            bold=True,
            color=tema.peligro,
            background_color=[0, 0, 0, 0],
            size_hint=(0.5, None),
            height=dp(36),
        )
        b.efecto_color = tema.peligro
        b.bind(pos=lambda w, *a: self._redibujar_btn_peligro(w), size=lambda w, *a: self._redibujar_btn_peligro(w))
        b.bind(on_release=lambda *a: callback())
        self._redibujar_btn_peligro(b)
        return b

    def _redibujar_btn_peligro(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.peligro[:3], 0.5)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _confirmar_quitar_presupuesto(self):
        cat = self.categoria_filtro
        ModalConfirmar(
            "Quitar presupuesto",
            "¿Seguro que quieres quitar el presupuesto de esta categoría?",
            al_confirmar=lambda: (estado.eliminar_presupuesto(cat), mostrar_aviso("Presupuesto eliminado")),
        ).open()

    def _confirmar_eliminar_categoria(self):
        cat = self.categoria_filtro
        ModalConfirmar(
            "Eliminar categoría",
            "¿Seguro que quieres eliminar esta categoría y su presupuesto? Los gastos ya registrados se conservan.",
            al_confirmar=lambda: self._eliminar_categoria(cat),
        ).open()

    def _eliminar_categoria(self, cat):
        self.categoria_filtro = None
        estado.eliminar_categoria(cat)
        mostrar_aviso("Categoría eliminada")

    def _elegir_categoria(self, cat):
        if self.categoria_filtro is not None and self.categoria_filtro.lower() == cat.lower():
            self.categoria_filtro = None
        else:
            self.categoria_filtro = cat
        self._cargar_chips()
        self._cargar_cuadricula()

    def abrir_modal_nuevo_presupuesto(self):
        ModalNuevoPresupuesto(al_guardar=self._cargar_cuadricula).open()

    def abrir_modal_editar_limites(self):
        ModalEditarLimites().open()

    def abrir_modal_nueva_categoria(self):
        ModalNuevaCategoria().open()

    def _actualizar_kpis(self, *args):
        self.tarjeta_total.actualizar_valor(f"$ {estado.presupuesto_total:,.2f}")
        self.tarjeta_gastado.actualizar_valor(f"$ {estado.total_gastado:,.2f}")
        self.tarjeta_disp.actualizar_valor(f"$ {estado.presupuesto_total - estado.total_gastado:,.2f}")
        pct = int((estado.total_gastado / estado.presupuesto_total) * 100) if estado.presupuesto_total > 0 else 0
        self.tarjeta_gastado.badge.etiqueta.text = f"{pct}% utilizado"

    def refrescar_grid(self, *args):
        self._cargar_cuadricula()

    def refrescar_chips(self, *args):
        self._cargar_chips()

    def actualizar_tema(self, *args):
        self._redibujar_btn_contorno(self.btn_editar)
        self.btn_editar.color = tema.texto_principal
        self._redibujar_btn_primario(self.btn_nuevo)
        self._redibujar_btn_nueva_cat(self.btn_nueva_cat)
        self.btn_nueva_cat.color = tema.primario
        self.tarjeta_total.actualizar_tema()
        self.tarjeta_gastado.actualizar_tema()
        self.tarjeta_disp.actualizar_tema()
        self.lbl_sec1.color = tema.texto_principal
        self.lbl_c_tit.color = tema.texto_principal
        self.lbl_c_sub.color = tema.texto_atenuado
        self._cargar_cuadricula()
        self._cargar_chips()
        