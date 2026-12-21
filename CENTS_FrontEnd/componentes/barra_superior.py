"""
CENTS - Barra Superior (TopBar)
Muestra título de pantalla, fecha con icono, perfil del usuario y botón de acción.
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.properties import StringProperty, ObjectProperty
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivymd.icon_definitions import md_icons
from tema import tema
from iconos import con_icono, glifo
from utilidades import nombre_mes, mes_actual
from efectos import aplicar_efecto_boton
from estado_app import estado
from componentes.tarjetas import AvatarCircular
from componentes.calendario import ModalCalendario


class BotonCapsulaPerfil(ButtonBehavior, BoxLayout):
    """Cápsula interactiva del perfil: avatar + texto en escritorio, solo avatar circular dp(40) en móvil."""
    def __init__(self, al_click=None, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint=(None, None),
            size=(dp(184), dp(42)),
            padding=[dp(6), dp(4), dp(10), dp(4)],
            spacing=dp(8),
            pos_hint={"center_y": 0.5},
            **kwargs,
        )
        self.al_click = al_click
        self.compacto = False

        self.avatar = AvatarCircular(usuario=True, texto="U", diametro=dp(32), pos_hint={"center_y": 0.5})
        self.add_widget(self.avatar)

        self.caja_nom = BoxLayout(orientation="vertical", spacing=0)
        self.lbl_nom_usuario = Label(
            text=f"[b]{estado.usuario_actual.get('nombre', 'Usuario 1')}[/b]",
            markup=True,
            font_size=sp(12),
            color=tema.texto_principal,
            halign="left",
            shorten=True,
            shorten_from="right",
        )
        self.lbl_nom_usuario.bind(size=self.lbl_nom_usuario.setter("text_size"))

        self.lbl_rol_usuario = Label(
            text="Perfil/Editar Perfil",
            font_size=sp(10),
            color=tema.texto_atenuado,
            halign="left",
        )
        self.lbl_rol_usuario.bind(size=self.lbl_rol_usuario.setter("text_size"))

        self.caja_nom.add_widget(self.lbl_nom_usuario)
        self.caja_nom.add_widget(self.lbl_rol_usuario)
        self.add_widget(self.caja_nom)

        self.bind(pos=self._actualizar_fondo, size=self._actualizar_fondo)
        tema.enlazar_modo(self._actualizar_fondo)
        estado.bind(usuario_actual=self._actualizar_datos_usuario)
        aplicar_efecto_boton(self, radio=dp(20))
        self._actualizar_fondo()

    def establecer_compacto(self, es_compacto):
        self.compacto = es_compacto
        if es_compacto:
            if self.caja_nom.parent is self:
                self.remove_widget(self.caja_nom)
            self.size = (dp(40), dp(40))
            self.padding = [dp(4), dp(4), dp(4), dp(4)]
        else:
            if self.caja_nom.parent is None:
                self.add_widget(self.caja_nom)
            self.size = (dp(184), dp(42))
            self.padding = [dp(6), dp(4), dp(10), dp(4)]
        self._actualizar_fondo()

    def _actualizar_fondo(self, *args):
        self.canvas.before.clear()
        radio = dp(20) if self.compacto else dp(21)
        with self.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[radio])
            Color(*tema.borde)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, radio), width=1)
        self.lbl_nom_usuario.color = tema.texto_principal
        self.lbl_rol_usuario.color = tema.texto_atenuado

    def _actualizar_datos_usuario(self, *args):
        self.lbl_nom_usuario.text = f"[b]{estado.usuario_actual.get('nombre', 'Usuario 1')}[/b]"
        iniciales = estado.usuario_actual.get("iniciales", "U")
        self.avatar.establecer_texto(iniciales[:2])

    def on_release(self):
        if self.al_click:
            self.al_click()


class PildoraFecha(ButtonBehavior, BoxLayout):
    """Píldora clicable para abrir el calendario desde la barra superior."""
    pass


class BarraSuperior(BoxLayout):
    texto_titulo = StringProperty("Panel financiero")
    texto_subtitulo = StringProperty("Resumen general de tus finanzas")
    al_click_perfil = ObjectProperty(None)
    al_click_accion = ObjectProperty(None)
    al_alternar_menu = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(76),
            padding=[dp(12), dp(10), dp(12), dp(10)],
            spacing=dp(8),
            **kwargs,
        )
        self.bind(pos=self._actualizar_fondo, size=self._actualizar_fondo)
        tema.enlazar_modo(self._actualizar_fondo)
        self._construir_ui()

    def _actualizar_fondo(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*tema.fondo_app)
            RoundedRectangle(pos=self.pos, size=self.size)
            Color(*tema.borde)
            Line(points=[self.x, self.y, self.x + self.width, self.y], width=1)

    def _construir_ui(self):
        # 1. Títulos Izquierda (con botón menú)
        fila_titulos = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_x=1)
        self.btn_menu = Button(
            text=glifo("menu-right"),
            font_name="Icons",
            font_size=sp(24),
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            pos_hint={"center_y": 0.5},
            background_normal="",
            background_color=tema.fondo_sutil,
            color=tema.primario,
        )
        self.btn_menu.bind(on_release=lambda *a: self.al_alternar_menu() if self.al_alternar_menu else None)
        fila_titulos.add_widget(self.btn_menu)

        caja_titulo = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_x=1)
        self.lbl_titulo = Label(
            text=f"[b]{self.texto_titulo}[/b]",
            markup=True,
            font_size=sp(17),
            color=tema.texto_principal,
            halign="left",
            valign="middle",
        )
        self.lbl_titulo.bind(size=self.lbl_titulo.setter("text_size"))
        caja_titulo.add_widget(self.lbl_titulo)

        self.lbl_subtitulo = Label(
            text=self.texto_subtitulo,
            font_size=sp(11.5),
            color=tema.texto_secundario,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        self.lbl_subtitulo.bind(size=self.lbl_subtitulo.setter("text_size"))
        caja_titulo.add_widget(self.lbl_subtitulo)
        fila_titulos.add_widget(caja_titulo)
        self.add_widget(fila_titulos)

        # 2. Controles Derecha (fecha, botón acción, perfil)
        self.caja_derecha = BoxLayout(
            orientation="horizontal",
            spacing=dp(8),
            size_hint=(None, None),
            height=dp(42),
            pos_hint={"center_y": 0.5},
        )
        self.caja_derecha.bind(minimum_width=self._ajustar_ancho_derecha)

        # Píldora de fecha interactiva
        self.pildora_fecha = PildoraFecha(
            orientation="horizontal",
            size_hint=(None, None),
            size=(dp(160), dp(40)),
            padding=[dp(8), dp(4), dp(8), dp(4)],
            spacing=dp(6),
            pos_hint={"center_y": 0.5},
        )
        self.pildora_fecha.bind(
            pos=lambda w, *a: self._redibujar_pildora(w),
            size=lambda w, *a: self._redibujar_pildora(w),
            on_release=lambda *a: self._abrir_calendario(),
        )

        self.ico_cal = Label(
            text=md_icons.get("calendar-month-outline", "📅"),
            font_name="Icons",
            font_size=sp(15),
            color=tema.primario,
            size_hint=(None, 1),
            width=dp(18),
            halign="center",
            valign="middle",
        )
        self.ico_cal.bind(size=self.ico_cal.setter("text_size"))
        self.lbl_f = Label(
            text=nombre_mes(mes_actual()),
            font_size=sp(11),
            color=tema.texto_secundario,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right",
        )
        self.lbl_f.bind(size=self.lbl_f.setter("text_size"))
        self.pildora_fecha.add_widget(self.ico_cal)
        self.pildora_fecha.add_widget(self.lbl_f)
        self.caja_derecha.add_widget(self.pildora_fecha)
        self._redibujar_pildora(self.pildora_fecha)

        # Botón contextual de acción (ej. + Nuevo ingreso)
        self.btn_accion = Button(
            text=con_icono("Nuevo", "plus-circle-outline"),
            markup=True,
            font_size=sp(11),
            bold=True,
            color=[1, 1, 1, 1],
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(None, None),
            size=(dp(132), dp(40)),
            pos_hint={"center_y": 0.5},
            shorten=True,
            shorten_from="right",
        )
        self.btn_accion.bind(
            pos=lambda w, *a: self._redibujar_btn_accion(w),
            size=lambda w, *a: self._redibujar_btn_accion(w),
            state=lambda w, *a: self._redibujar_btn_accion(w),
        )
        self.btn_accion.bind(on_release=lambda *a: self.manejar_accion())
        self.btn_accion.efecto_sobre_primario = True
        self.caja_derecha.add_widget(self.btn_accion)
        self.btn_accion.opacity = 0
        self.btn_accion.disabled = True

        # Cápsula de perfil del usuario
        self.btn_perfil = BotonCapsulaPerfil(al_click=self.manejar_click_perfil)
        self.caja_derecha.add_widget(self.btn_perfil)

        self.add_widget(self.caja_derecha)

        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()

    def _ajustar_ancho_derecha(self, w, val):
        if Window.width >= dp(700):
            w.width = val

    def _redibujar_pildora(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(8)])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _redibujar_btn_accion(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == "down":
                Color(*tema.primario_hover)
            else:
                Color(*tema.primario)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(8)])

    def actualizar_encabezado(self, titulo, subtitulo, texto_accion=None):
        self.texto_titulo = titulo
        self.texto_subtitulo = subtitulo
        self.lbl_titulo.text = f"[b]{titulo}[/b]"
        self.lbl_subtitulo.text = subtitulo
        if texto_accion:
            self.btn_accion.text = texto_accion
            self.btn_accion.opacity = 1
            self.btn_accion.disabled = False
        else:
            self.btn_accion.opacity = 0
            self.btn_accion.disabled = True

    def manejar_accion(self):
        if self.al_click_accion:
            self.al_click_accion()

    def manejar_click_perfil(self):
        if self.al_click_perfil:
            self.al_click_perfil()

    def _abrir_calendario(self):
        ModalCalendario(al_elegir=self._al_elegir_fecha).open()

    def _al_elegir_fecha(self, fecha):
        self.lbl_f.text = nombre_mes((fecha.year, fecha.month))

    def actualizar_tema(self, *args):
        self._actualizar_fondo()
        self.lbl_titulo.color = tema.texto_principal
        self.lbl_subtitulo.color = tema.texto_secundario
        self._redibujar_pildora(self.pildora_fecha)
        self.ico_cal.color = tema.primario
        self.lbl_f.color = tema.texto_secundario
        self._redibujar_btn_accion(self.btn_accion)
        self.btn_perfil._actualizar_fondo()

    def actualizar_icono_menu(self, abierto):
        self.btn_menu.text = glifo("menu-left" if abierto else "menu-right")

    def _actualizar_responsive(self, *args):
        es_movil = Window.width < dp(700)
        if es_movil:
            self.orientation = "vertical"
            self.height = dp(116)
            self.padding = [dp(12), dp(10), dp(12), dp(8)]
            self.btn_menu.width = dp(40)
            self.btn_menu.opacity = 1

            self.caja_derecha.size_hint_x = 1
            self.caja_derecha.height = dp(42)

            self.pildora_fecha.size_hint_x = 0.42
            self.pildora_fecha.height = dp(40)

            self.btn_accion.size_hint_x = 0.38
            self.btn_accion.height = dp(40)

            self.btn_perfil.establecer_compacto(True)
        else:
            self.orientation = "horizontal"
            self.height = dp(76)
            self.padding = [dp(24), dp(12), dp(24), dp(12)]
            self.btn_menu.width = dp(40)
            self.btn_menu.opacity = 1
            self.btn_menu.disabled = False

            self.caja_derecha.size_hint_x = None
            self.caja_derecha.height = dp(42)

            self.pildora_fecha.size_hint_x = None
            self.pildora_fecha.size = (dp(176), dp(38))

            self.btn_accion.size_hint_x = None
            self.btn_accion.size = (dp(132), dp(38))

            self.btn_perfil.establecer_compacto(False)