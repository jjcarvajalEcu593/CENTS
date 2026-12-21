"""
CENTS - Barra Lateral de Navegación (Sidebar)
Navegación profesional estilo SaaS con iconos nativos Material Design
y adaptación dinámica a Modo Claro y Modo Oscuro.
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, RoundedRectangle, Rectangle, Line
from kivy.properties import StringProperty, BooleanProperty, ObjectProperty
from kivy.metrics import dp, sp
from kivymd.icon_definitions import md_icons
from tema import tema
from iconos import con_icono
from efectos import aplicar_efecto_boton
from componentes.tarjetas import AvatarCircular


def _auto_label(texto, tam_sp=11, color=None, bold=False, markup=False, halign="left", valign="top"):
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


class BotonElementoMenu(ButtonBehavior, BoxLayout):
    activo = BooleanProperty(False)
    pantalla_destino = StringProperty("")

    def __init__(self, texto="", clave_icono="view-dashboard-outline", destino="", **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(46),
            padding=[dp(14), 0, dp(14), 0],
            spacing=dp(14),
            **kwargs,
        )
        self.contenido_texto = texto
        self.clave_icono = clave_icono
        self.pantalla_destino = destino

        # Icono cuadrado fijo centrado verticalmente
        self.ico = Label(
            text=md_icons.get(clave_icono, "●"),
            font_name="Icons",
            font_size=dp(22),
            size_hint=(None, None),
            size=(dp(24), dp(24)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
        )
        self.ico.bind(size=self.ico.setter("text_size"))
        self.add_widget(self.ico)

        # Etiqueta de texto
        self.lbl = Label(
            text=texto,
            font_size=sp(13),
            size_hint_x=1,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        self.lbl.bind(size=self.lbl.setter("text_size"))
        self.add_widget(self.lbl)

        self.bind(
            pos=self._actualizar_fondo,
            size=self._actualizar_fondo,
            state=self._actualizar_fondo,
            activo=self._actualizar_fondo,
        )
        aplicar_efecto_boton(self, radio=dp(8))
        tema.enlazar_modo(self._actualizar_fondo)
        self._actualizar_fondo()

    def _actualizar_fondo(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            if self.activo:
                Color(*tema.fondo_resaltado)
                RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
                Color(*tema.primario)
                RoundedRectangle(pos=(self.x, self.y + dp(6)), size=(dp(4), self.height - dp(12)), radius=[dp(2)])
                self.ico.color = tema.primario
                self.lbl.color = tema.primario
                self.lbl.bold = True
            else:
                if self.state == "down":
                    Color(*tema.fondo_sutil)
                    RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
                else:
                    Color(0, 0, 0, 0)
                    RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
                self.ico.color = tema.texto_secundario
                self.lbl.color = tema.texto_secundario
                self.lbl.bold = False


class MenuLateral(BoxLayout):
    """Barra lateral fija de navegación."""
    al_navegar = ObjectProperty(None)
    al_mostrar_consejos = ObjectProperty(None)
    al_cerrar = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint=(None, 1),
            width=dp(250),
            padding=[dp(12), dp(12), dp(12), dp(28)],
            spacing=dp(12),
            **kwargs,
        )
        self.botones_menu = {}
        self.bind(pos=self._actualizar_fondo, size=self._actualizar_fondo)
        tema.enlazar_modo(self._actualizar_fondo)
        self._construir_ui()

    def _actualizar_fondo(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*tema.fondo_barra_lateral)
            Rectangle(pos=self.pos, size=self.size)
            Color(*tema.borde)
            Line(points=[self.x + self.width, self.y, self.x + self.width, self.y + self.height], width=1)

    def _color_sec(self):
        return tema.texto_atenuado if tema.modo == "oscuro" else (0.392, 0.455, 0.545, 1)  # #64748B

    def _construir_ui(self):
        # 1. Logotipo: [C] CENTS
        caja_logo = BoxLayout(
            orientation="horizontal",
            spacing=dp(12),
            padding=[dp(4), dp(8), dp(4), dp(4)],
            size_hint_y=None,
            height=dp(52),
        )
        self.logo_avatar = AvatarCircular(
            texto="C",
            diametro=dp(38),
            color_fondo=[0.145, 0.388, 0.922, 1],
            pos_hint={"center_y": 0.5},
        )
        caja_logo.add_widget(self.logo_avatar)

        self.lbl_cents = Label(
            text="[b]CENTS[/b]",
            markup=True,
            font_size=sp(20),
            color=tema.texto_principal,
            halign="left",
            valign="middle",
        )

        # Botón triángulo dentro de la barra lateral para cerrarla
        self.btn_cerrar_menu = Button(
            text=md_icons.get("menu-left", "◀"),
            font_name="Icons",
            font_size=sp(24),
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            pos_hint={"center_y": 0.5},
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            color=tema.primario,
        )
        self.btn_cerrar_menu.bind(
            on_release=lambda *a: self.al_cerrar() if self.al_cerrar else None
        )
        caja_logo.add_widget(self.btn_cerrar_menu)

        self.lbl_cents.bind(size=self.lbl_cents.setter("text_size"))
        caja_logo.add_widget(self.lbl_cents)
        self.add_widget(caja_logo)

        # 2. Encabezado de Sección: MENÚ PRINCIPAL (sin recortes arriba)
        caja_sec = BoxLayout(
            orientation="vertical",
            padding=[dp(14), dp(8), dp(14), dp(4)],
            size_hint_y=None,
        )
        caja_sec.bind(minimum_height=caja_sec.setter("height"))
        self.lbl_sec = _auto_label("MENÚ PRINCIPAL", tam_sp=11, color=self._color_sec(), bold=True)
        caja_sec.add_widget(self.lbl_sec)
        self.add_widget(caja_sec)

        # 3. Lista de Opciones de Navegación con Material Design Icons
        elementos = [
            ("Inicio", "view-dashboard-outline", "inicio"),
            ("Ingresos", "cash-plus", "ingresos"),
            ("Gastos", "cash-minus", "gastos"),
            ("Presupuestos", "chart-pie", "presupuestos"),
            ("Inversiones", "trending-up", "inversiones"),
            ("Configuración", "cog-outline", "configuracion"),
        ]

        contenedor_nav = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
        contenedor_nav.bind(minimum_height=contenedor_nav.setter("height"))

        for texto, clave_ico, destino in elementos:
            btn = BotonElementoMenu(texto=texto, clave_icono=clave_ico, destino=destino)
            btn.bind(on_release=lambda b, d=destino: self.manejar_navegacion(d))
            self.botones_menu[destino] = btn
            contenedor_nav.add_widget(btn)

        self.add_widget(contenedor_nav)

        # Espaciador flexible
        self.add_widget(Widget())

        # 4. Tarjeta Inferior: Consejo del día (todo contenido dentro del mismo padding)
        self.tarjeta_consejo = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=dp(14),
            spacing=dp(8),
        )
        self.tarjeta_consejo.bind(
            minimum_height=self.tarjeta_consejo.setter("height"),
            pos=lambda w, *a: self._redibujar_tarjeta_consejo(w),
            size=lambda w, *a: self._redibujar_tarjeta_consejo(w),
        )

        fila_tit_c = BoxLayout(orientation="horizontal", spacing=dp(6), size_hint_y=None, height=dp(24))
        self.ico_consejo = Label(
            text=md_icons.get("lightbulb-on-outline", "💡"),
            font_name="Icons",
            font_size=dp(18),
            color=tema.primario,
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
        )
        self.ico_consejo.bind(size=self.ico_consejo.setter("text_size"))
        self.tit_consejo = Label(
            text="[b]Consejo del día[/b]",
            markup=True,
            font_size=sp(13),
            color=tema.primario,
            halign="left",
            valign="middle",
        )
        self.tit_consejo.bind(size=self.tit_consejo.setter("text_size"))
        fila_tit_c.add_widget(self.ico_consejo)
        fila_tit_c.add_widget(self.tit_consejo)
        self.tarjeta_consejo.add_widget(fila_tit_c)

        self.txt_consejo = _auto_label(
            "Revisa tus gastos cada semana para mantener tu presupuesto.",
            tam_sp=11,
            color=tema.texto_secundario,
        )
        self.tarjeta_consejo.add_widget(self.txt_consejo)

        self.btn_ver_consejos = Button(
            text=con_icono("Ver consejos", "eye-outline", derecha=True),
            markup=True,
            font_size=sp(12),
            bold=True,
            color=tema.primario,
            halign="left",
            valign="middle",
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=dp(36),
        )
        self.btn_ver_consejos.bind(size=self.btn_ver_consejos.setter("text_size"))
        self.btn_ver_consejos.bind(on_release=lambda *a: self.mostrar_consejos())
        self.tarjeta_consejo.add_widget(self.btn_ver_consejos)

        self.add_widget(self.tarjeta_consejo)
        self._redibujar_tarjeta_consejo(self.tarjeta_consejo)
        self.establecer_activo("inicio")

    def _redibujar_tarjeta_consejo(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if tema.modo == "oscuro":
                Color(0.10, 0.15, 0.24, 1)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(12)])
                Color(0.20, 0.28, 0.42, 1)
                Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(12)), width=1)
            else:
                Color(0.937, 0.965, 1.0, 1)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(12)])
                Color(*tema.borde)
                Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(12)), width=1)

    def establecer_activo(self, destino):
        for d, btn in self.botones_menu.items():
            btn.activo = (d == destino)

    def manejar_navegacion(self, destino):
        self.establecer_activo(destino)
        if self.al_navegar:
            self.al_navegar(destino)

    def mostrar_consejos(self):
        if self.al_mostrar_consejos:
            self.al_mostrar_consejos()

    def actualizar_tema(self, *args):
        self._actualizar_fondo()
        self.lbl_cents.color = tema.texto_principal
        self.lbl_sec.color = self._color_sec()
        for btn in self.botones_menu.values():
            btn._actualizar_fondo()
        self._redibujar_tarjeta_consejo(self.tarjeta_consejo)
        self.ico_consejo.color = tema.primario
        self.tit_consejo.color = tema.primario
        self.txt_consejo.color = tema.texto_secundario
        self.btn_ver_consejos.color = tema.primario
