"""
CENTS - Pantallas de Perfil y Seguridad
- VistaMiPerfil ("Mi perfil")
- VistaEditarPerfil ("Editar perfil")
- VistaCambiarContrasena ("Cambiar contraseña")
"""

import re
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.properties import ObjectProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivymd.icon_definitions import md_icons
from tema import tema
from i18n import nombre_moneda
from estado_app import estado
from componentes.avisos import mostrar_aviso
from componentes.selector_foto import elegir_foto
from componentes.tarjetas import TarjetaBase, BotonPrimario, EntradaTexto, AvatarCircular


def _auto_label(texto, tam_sp=12, color=None, bold=False, markup=False, halign="left", valign="top"):
    """Label obligatorio: size_hint_y=None, height=texture_size[1], text_size=(width, None)."""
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


class VistaMiPerfil(ScrollView):
    al_editar = ObjectProperty(None)
    al_cambiar_clave = ObjectProperty(None)
    al_cerrar_sesion = ObjectProperty(None)
    al_volver = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.etiquetas_campo = []
        self._construir_ui()
        estado.bind(usuario_actual=self.refrescar_perfil)
        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()

    def _construir_ui(self):
        contenedor = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            padding=dp(14),
            size_hint_y=None,
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        self.lbl_sub = _auto_label(
            "Consulta y administra la información de tu cuenta.",
            tam_sp=12.5,
            color=tema.texto_secundario,
        )
        contenedor.add_widget(self.lbl_sub)

        # 1. Tarjeta Avatar + Cambiar foto
        self.tarjeta_av = TarjetaBase(
            orientation="horizontal",
            padding=dp(14),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta_av.bind(minimum_height=self.tarjeta_av.setter("height"))

        self.avatar = AvatarCircular(
            usuario=True,
            texto=estado.usuario_actual.get("iniciales", "SG")[:2],
            diametro=dp(48),
            pos_hint={"center_y": 0.5},
        )
        self.tarjeta_av.add_widget(self.avatar)

        info_u = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
            size_hint_y=None,
            pos_hint={"center_y": 0.5},
        )
        info_u.bind(minimum_height=info_u.setter("height"))
        self.lbl_tarjeta_nom = _auto_label(
            estado.usuario_actual["nombre"],
            tam_sp=15,
            color=tema.texto_principal,
            bold=True,
        )
        self.lbl_tarjeta_correo = _auto_label(
            estado.usuario_actual["correo"],
            tam_sp=12,
            color=tema.texto_secundario,
        )
        info_u.add_widget(self.lbl_tarjeta_nom)
        info_u.add_widget(self.lbl_tarjeta_correo)
        self.tarjeta_av.add_widget(info_u)

        self.btn_cambiar_foto = Button(
            text="Cambiar foto",
            font_size=sp(12),
            bold=True,
            color=tema.primario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(None, None),
            size=(dp(115), dp(36)),
            pos_hint={"center_y": 0.5},
        )
        self.btn_cambiar_foto.bind(
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            size=lambda w, *a: self._redibujar_btn_contorno(w),
            state=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_cambiar_foto.bind(on_release=lambda *a: elegir_foto())
        self.tarjeta_av.add_widget(self.btn_cambiar_foto)
        contenedor.add_widget(self.tarjeta_av)

        # 2. Tarjeta: Información personal
        self.tarjeta_p = TarjetaBase(
            orientation="vertical",
            padding=dp(14),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta_p.bind(minimum_height=self.tarjeta_p.setter("height"))
        self.lbl_p_tit = _auto_label(
            "Información personal",
            tam_sp=15,
            color=tema.texto_principal,
            bold=True,
        )
        self.tarjeta_p.add_widget(self.lbl_p_tit)

        self.grid_p = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        self.grid_p.bind(minimum_height=self.grid_p.setter("height"))
        self.val_p_nom = self._crear_campo_dato("NOMBRE COMPLETO", estado.usuario_actual["nombre"], self.grid_p)
        self.val_p_tel = self._crear_campo_dato("TELÉFONO", estado.usuario_actual["telefono"], self.grid_p)
        self.val_p_cor = self._crear_campo_dato("CORREO ELECTRÓNICO", estado.usuario_actual["correo"], self.grid_p)
        self.val_p_tip = self._crear_campo_dato("TIPO DE CUENTA", estado.usuario_actual["tipo_cuenta"], self.grid_p)
        self.tarjeta_p.add_widget(self.grid_p)
        contenedor.add_widget(self.tarjeta_p)

        # 3. Tarjeta: Datos de la cuenta
        self.tarjeta_d = TarjetaBase(
            orientation="vertical",
            padding=dp(14),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta_d.bind(minimum_height=self.tarjeta_d.setter("height"))
        self.lbl_d_tit = _auto_label(
            "Datos de la cuenta",
            tam_sp=15,
            color=tema.texto_principal,
            bold=True,
        )
        self.tarjeta_d.add_widget(self.lbl_d_tit)

        self.grid_d = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        self.grid_d.bind(minimum_height=self.grid_d.setter("height"))
        self.val_d_id = self._crear_campo_dato("ID DE USUARIO", estado.usuario_actual["id"], self.grid_d)
        self.val_d_fec = self._crear_campo_dato("FECHA DE REGISTRO", estado.usuario_actual["fecha_registro"], self.grid_d)
        self.val_d_mon = self._crear_campo_dato("MONEDA PRINCIPAL", f"{estado.usuario_actual['moneda']} {nombre_moneda()}", self.grid_d)
        self.val_d_not = self._crear_campo_dato("NOTA", "Tu información se utiliza para personalizar tu experiencia.", self.grid_d)
        self.tarjeta_d.add_widget(self.grid_d)
        contenedor.add_widget(self.tarjeta_d)

        # 4. Tarjeta: Seguridad (botón en segunda fila a ancho completo)
        self.tarjeta_s = TarjetaBase(
            orientation="vertical",
            padding=dp(14),
            spacing=dp(10),
            size_hint_y=None,
        )
        self.tarjeta_s.bind(minimum_height=self.tarjeta_s.setter("height"))
        self.lbl_s_tit = _auto_label("Seguridad", tam_sp=15, color=tema.texto_principal, bold=True)
        self.tarjeta_s.add_widget(self.lbl_s_tit)

        self.lbl_s_info = _auto_label(
            "Contraseña\n[size=11sp][color=#94A3B8]Última actualización: hace 30 días[/color][/size]",
            tam_sp=13,
            color=tema.texto_principal,
            markup=True,
        )
        self.tarjeta_s.add_widget(self.lbl_s_info)

        self.btn_chg_s = Button(
            text="Cambiar contraseña",
            font_size=sp(13),
            bold=True,
            color=tema.primario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=dp(40),
        )
        self.btn_chg_s.bind(
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            size=lambda w, *a: self._redibujar_btn_contorno(w),
            state=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_chg_s.bind(on_release=lambda *a: self.ir_cambiar_clave())
        self.tarjeta_s.add_widget(self.btn_chg_s)
        contenedor.add_widget(self.tarjeta_s)

        # 5. Botones finales en 2 filas sin apretarse
        fila_acciones_1 = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(42))

        self.btn_regresar = Button(
            text="Regresar",
            font_size=sp(13),
            bold=True,
            color=tema.texto_secundario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(0.45, None),
            height=dp(42),
        )
        self.btn_regresar.bind(
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            size=lambda w, *a: self._redibujar_btn_contorno(w),
            state=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_regresar.bind(on_release=lambda *a: self.volver())
        fila_acciones_1.add_widget(self.btn_regresar)

        self.btn_editar = BotonPrimario(text="Editar perfil", size_hint=(0.55, None), height=dp(42))
        self.btn_editar.bind(on_release=lambda *a: self.ir_editar_perfil())
        fila_acciones_1.add_widget(self.btn_editar)
        contenedor.add_widget(fila_acciones_1)

        self.btn_salir = Button(
            text="Cerrar sesión",
            font_size=sp(13),
            bold=True,
            color=tema.peligro,
            halign="center",
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=dp(40),
        )
        self.btn_salir.bind(
            pos=lambda w, *a: self._redibujar_btn_peligro(w),
            size=lambda w, *a: self._redibujar_btn_peligro(w),
            state=lambda w, *a: self._redibujar_btn_peligro(w),
        )
        self.btn_salir.bind(on_release=lambda *a: self.cerrar_sesion())
        contenedor.add_widget(self.btn_salir)

        self.add_widget(contenedor)

    def _actualizar_responsive(self, *args):
        cols = 1 if Window.width < dp(700) else 2
        self.grid_p.cols = cols
        self.grid_d.cols = cols
        self.grid_p.spacing = dp(10) if cols == 1 else dp(12)
        self.grid_d.spacing = dp(10) if cols == 1 else dp(12)

    def _crear_campo_dato(self, etiqueta, valor, padre):
        col = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_y=None)
        col.bind(minimum_height=col.setter("height"))
        lbl_k = _auto_label(etiqueta, tam_sp=10.5, color=tema.texto_atenuado, bold=True)
        lbl_v = _auto_label(valor, tam_sp=13, color=tema.texto_principal)
        self.etiquetas_campo.append((lbl_k, lbl_v))
        col.add_widget(lbl_k)
        col.add_widget(lbl_v)
        padre.add_widget(col)
        return lbl_v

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

    def _redibujar_btn_peligro(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == "down":
                Color(0.9, 0.2, 0.2, 0.15)
            else:
                Color(0, 0, 0, 0)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(8)])
            Color(*tema.peligro)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def ir_editar_perfil(self):
        if self.al_editar:
            self.al_editar()

    def ir_cambiar_clave(self):
        if self.al_cambiar_clave:
            self.al_cambiar_clave()

    def cerrar_sesion(self):
        if self.al_cerrar_sesion:
            self.al_cerrar_sesion()

    def volver(self):
        if self.al_volver:
            self.al_volver()

    def refrescar_perfil(self, *args):
        u = estado.usuario_actual
        self.lbl_tarjeta_nom.text = f"[b]{u['nombre']}[/b]"
        self.lbl_tarjeta_correo.text = u["correo"]
        self.val_p_nom.text = u["nombre"]
        self.val_p_tel.text = u["telefono"]
        self.val_p_cor.text = u["correo"]
        self.val_p_tip.text = u["tipo_cuenta"]
        self.val_d_id.text = u["id"]
        self.val_d_fec.text = u["fecha_registro"]
        self.val_d_mon.text = f"{u['moneda']} {nombre_moneda()}"
        self.avatar.establecer_texto(u.get("iniciales", "SG")[:2])

    def actualizar_tema(self, *args):
        self.lbl_sub.color = tema.texto_secundario
        self.lbl_tarjeta_nom.color = tema.texto_principal
        self.lbl_tarjeta_correo.color = tema.texto_secundario
        self._redibujar_btn_contorno(self.btn_cambiar_foto)
        self.btn_cambiar_foto.color = tema.primario
        self.lbl_p_tit.color = tema.texto_principal
        self.lbl_d_tit.color = tema.texto_principal
        self.lbl_s_tit.color = tema.texto_principal
        self.lbl_s_info.color = tema.texto_principal
        self._redibujar_btn_contorno(self.btn_chg_s)
        self.btn_chg_s.color = tema.primario
        self._redibujar_btn_peligro(self.btn_salir)
        self._redibujar_btn_contorno(self.btn_regresar)
        self.btn_regresar.color = tema.texto_secundario
        self.btn_editar._actualizar_fondo()
        for lbl_k, lbl_v in self.etiquetas_campo:
            lbl_k.color = tema.texto_atenuado
            lbl_v.color = tema.texto_principal


class VistaEditarPerfil(ScrollView):
    al_guardar = ObjectProperty(None)
    al_cancelar = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.etiquetas_input = []
        self._construir_ui()
        estado.bind(usuario_actual=self.refrescar)
        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()

    def _construir_ui(self):
        contenedor = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            padding=dp(14),
            size_hint_y=None,
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        self.lbl_sub = _auto_label(
            "Actualiza tu información personal.",
            tam_sp=12.5,
            color=tema.texto_secundario,
        )
        contenedor.add_widget(self.lbl_sub)

        tarjeta = TarjetaBase(
            orientation="vertical",
            padding=dp(14),
            spacing=dp(10),
            size_hint_y=None,
        )
        tarjeta.bind(minimum_height=tarjeta.setter("height"))

        self.lbl_foto_tit = _auto_label("Fotografía de perfil", tam_sp=11.5, color=tema.texto_atenuado, bold=True)
        tarjeta.add_widget(self.lbl_foto_tit)

        fila_foto = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None)
        fila_foto.bind(minimum_height=fila_foto.setter("height"))
        self.avatar_ed = AvatarCircular(
            usuario=True,
            texto="SG",
            diametro=dp(48),
            color_fondo=[0.25, 0.45, 0.90, 1],
            pos_hint={"center_y": 0.5},
        )
        fila_foto.add_widget(self.avatar_ed)

        self.btn_foto = Button(
            text="Cambiar fotografía",
            font_size=sp(12.5),
            bold=True,
            color=tema.primario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(None, None),
            size=(dp(150), dp(36)),
            pos_hint={"center_y": 0.5},
        )
        self.btn_foto.bind(
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            size=lambda w, *a: self._redibujar_btn_contorno(w),
            state=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_foto.bind(on_release=lambda *a: elegir_foto())
        fila_foto.add_widget(self.btn_foto)
        tarjeta.add_widget(fila_foto)

        # Campos de texto interactivos (responsive)
        self.grid = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))

        col_n = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
        col_n.bind(minimum_height=col_n.setter("height"))
        col_n.add_widget(self._crear_etiqueta("NOMBRE"))
        self.in_nombre = EntradaTexto(text=estado.usuario_actual["primer_nombre"])
        col_n.add_widget(self.in_nombre)
        self.grid.add_widget(col_n)

        col_a = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
        col_a.bind(minimum_height=col_a.setter("height"))
        col_a.add_widget(self._crear_etiqueta("APELLIDO"))
        self.in_apellido = EntradaTexto(text=estado.usuario_actual["apellido"])
        col_a.add_widget(self.in_apellido)
        self.grid.add_widget(col_a)

        col_c = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
        col_c.bind(minimum_height=col_c.setter("height"))
        col_c.add_widget(self._crear_etiqueta("CORREO ELECTRÓNICO"))
        self.in_correo = EntradaTexto(text=estado.usuario_actual["correo"])
        col_c.add_widget(self.in_correo)
        self.grid.add_widget(col_c)

        col_t = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
        col_t.bind(minimum_height=col_t.setter("height"))
        col_t.add_widget(self._crear_etiqueta("TELÉFONO"))
        self.in_telefono = EntradaTexto(text=estado.usuario_actual["telefono"])
        col_t.add_widget(self.in_telefono)
        self.grid.add_widget(col_t)

        tarjeta.add_widget(self.grid)

        fila_btn = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(42))

        self.btn_cancelar = Button(
            text="Cancelar",
            font_size=sp(13),
            bold=True,
            color=tema.texto_secundario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(0.45, None),
            height=dp(42),
        )
        self.btn_cancelar.bind(
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            size=lambda w, *a: self._redibujar_btn_contorno(w),
            state=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_cancelar.bind(on_release=lambda *a: self.cancelar())
        fila_btn.add_widget(self.btn_cancelar)

        self.btn_guardar = BotonPrimario(text="Guardar cambios", size_hint=(0.55, None), height=dp(42))
        self.btn_guardar.bind(on_release=lambda *a: self.guardar())
        fila_btn.add_widget(self.btn_guardar)

        tarjeta.add_widget(fila_btn)
        contenedor.add_widget(tarjeta)
        self.add_widget(contenedor)

    def _actualizar_responsive(self, *args):
        self.grid.cols = 1 if Window.width < dp(700) else 2

    def _crear_etiqueta(self, texto):
        lbl = _auto_label(texto, tam_sp=11, color=tema.texto_atenuado, bold=True)
        self.etiquetas_input.append(lbl)
        return lbl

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

    def refrescar(self, *args):
        u = estado.usuario_actual
        self.in_nombre.text = u.get("primer_nombre", "")
        self.in_apellido.text = u.get("apellido", "")
        self.in_correo.text = u.get("correo", "")
        self.in_telefono.text = u.get("telefono", "")
        self.avatar_ed.establecer_texto(u.get("iniciales", "U")[:2])

    def cancelar(self):
        if self.al_cancelar:
            self.al_cancelar()

    def guardar(self):
        p_nom = self.in_nombre.text.strip()
        p_ape = self.in_apellido.text.strip()
        nom_comp = f"{p_nom} {p_ape}".strip()
        cor = self.in_correo.text.strip()
        tel = self.in_telefono.text.strip()
        if not p_nom:
            mostrar_aviso("Escribe tu nombre.", "error")
            self.in_nombre.focus = True
            return
        if not p_ape:
            mostrar_aviso("Escribe tu apellido.", "error")
            self.in_apellido.focus = True
            return
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cor):
            mostrar_aviso("Ingresa un correo electrónico válido.", "error")
            self.in_correo.focus = True
            return
        if tel and not re.match(r"^\+?[\d\s\-()]{7,20}$", tel):
            mostrar_aviso("El teléfono no es válido.", "error")
            self.in_telefono.focus = True
            return

        ok, msg = estado.actualizar_perfil(
            nom_comp,
            cor,
            tel,
            primer_nombre=p_nom,
            apellido=p_ape,
            sincrono=True,
        )
        if not ok:
            mostrar_aviso(msg, "error")
            return
        mostrar_aviso("Perfil actualizado")

        if self.al_guardar:
            self.al_guardar()

    def actualizar_tema(self, *args):
        self.lbl_sub.color = tema.texto_secundario
        self.lbl_foto_tit.color = tema.texto_atenuado
        self._redibujar_btn_contorno(self.btn_foto)
        self.btn_foto.color = tema.primario
        for lbl in self.etiquetas_input:
            lbl.color = tema.texto_atenuado
        self.in_nombre._al_cambiar_tema()
        self.in_apellido._al_cambiar_tema()
        self.in_correo._al_cambiar_tema()
        self.in_telefono._al_cambiar_tema()
        self._redibujar_btn_contorno(self.btn_cancelar)
        self.btn_cancelar.color = tema.texto_secundario
        self.btn_guardar._actualizar_fondo()


class VistaCambiarContrasena(ScrollView):
    al_actualizar = ObjectProperty(None)
    al_cancelar = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.etiquetas_input = []
        self._construir_ui()
        estado.bind(usuario_actual=self.refrescar)

    def _construir_ui(self):
        contenedor = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            padding=dp(14),
            size_hint_y=None,
        )
        contenedor.bind(minimum_height=contenedor.setter("height"))

        self.lbl_sub = _auto_label(
            "Actualiza tu contraseña para mantener protegida tu cuenta.",
            tam_sp=12.5,
            color=tema.texto_secundario,
        )
        contenedor.add_widget(self.lbl_sub)

        tarjeta = TarjetaBase(
            orientation="vertical",
            padding=dp(14),
            spacing=dp(10),
            size_hint=(1, None),
        )
        tarjeta.bind(minimum_height=tarjeta.setter("height"))

        self.caja_icono = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            size=(dp(52), dp(52)),
            pos_hint={"center_x": 0.5},
        )
        self.caja_icono.bind(
            pos=lambda w, *a: self._redibujar_icono_candado(w),
            size=lambda w, *a: self._redibujar_icono_candado(w),
        )
        self.lbl_candado = Label(
            text=md_icons.get("lock-outline", "🔒"),
            font_name="Icons",
            font_size=sp(24),
            color=tema.primario,
            halign="center",
            valign="middle",
        )
        self.lbl_candado.bind(size=self.lbl_candado.setter("text_size"))
        self.caja_icono.add_widget(self.lbl_candado)
        tarjeta.add_widget(self.caja_icono)
        self._redibujar_icono_candado(self.caja_icono)

        self.lbl_tit_card = _auto_label(
            "Actualiza tu contraseña",
            tam_sp=17,
            color=tema.texto_principal,
            bold=True,
            halign="center",
        )
        tarjeta.add_widget(self.lbl_tit_card)

        formulario = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=None)
        formulario.bind(minimum_height=formulario.setter("height"))

        formulario.add_widget(self._crear_etiqueta("CONTRASEÑA ACTUAL"))
        self.in_actual = EntradaTexto(text="", hint_text="Ingresa tu contraseña actual", password=True)
        formulario.add_widget(self.in_actual)

        formulario.add_widget(self._crear_etiqueta("NUEVA CONTRASEÑA"))
        self.in_nueva = EntradaTexto(text="", hint_text="Ingresa tu nueva contraseña", password=True)
        formulario.add_widget(self.in_nueva)

        formulario.add_widget(self._crear_etiqueta("CONFIRMAR NUEVA CONTRASEÑA"))
        self.in_conf = EntradaTexto(text="", hint_text="Repite tu nueva contraseña", password=True)
        formulario.add_widget(self.in_conf)

        self.lbl_pautas = _auto_label(
            "Mínimo 8 caracteres, incluyendo letras y números.",
            tam_sp=11.5,
            color=tema.texto_atenuado,
        )
        formulario.add_widget(self.lbl_pautas)
        tarjeta.add_widget(formulario)

        fila_btn = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(42))

        self.btn_cancelar = Button(
            text="Cancelar",
            font_size=sp(13),
            bold=True,
            color=tema.texto_secundario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(0.45, None),
            height=dp(42),
        )
        self.btn_cancelar.bind(
            pos=lambda w, *a: self._redibujar_btn_contorno(w),
            size=lambda w, *a: self._redibujar_btn_contorno(w),
            state=lambda w, *a: self._redibujar_btn_contorno(w),
        )
        self.btn_cancelar.bind(on_release=lambda *a: self.cancelar())
        fila_btn.add_widget(self.btn_cancelar)

        self.btn_actualizar = BotonPrimario(text="Actualizar", size_hint=(0.55, None), height=dp(42))
        self.btn_actualizar.bind(on_release=lambda *a: self.actualizar())
        fila_btn.add_widget(self.btn_actualizar)

        tarjeta.add_widget(fila_btn)
        contenedor.add_widget(tarjeta)
        self.add_widget(contenedor)

    def _redibujar_icono_candado(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_resaltado)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(26)])

    def _crear_etiqueta(self, texto):
        lbl = _auto_label(texto, tam_sp=11, color=tema.texto_atenuado, bold=True)
        self.etiquetas_input.append(lbl)
        return lbl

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

    def refrescar(self, *args):
        self.in_actual.text = ""
        self.in_nueva.text = ""
        self.in_conf.text = ""

    def cancelar(self):
        if self.al_cancelar:
            self.al_cancelar()

    def actualizar(self):
        actual, nueva, conf = self.in_actual.text, self.in_nueva.text, self.in_conf.text
        if not actual:
            mostrar_aviso("Ingresa tu contraseña actual.", "error")
            self.in_actual.focus = True
            return
        if len(nueva) < 8 or not re.search(r"[A-Za-z]", nueva) or not re.search(r"\d", nueva):
            mostrar_aviso("La contraseña debe tener al menos 8 caracteres, con letras y números.", "error")
            self.in_nueva.focus = True
            return
        if nueva == actual:
            mostrar_aviso("La nueva contraseña debe ser distinta de la actual.", "error")
            self.in_nueva.focus = True
            return
        if nueva != conf:
            mostrar_aviso("Las contraseñas no coinciden.", "error")
            self.in_conf.focus = True
            return
        ok, msg = estado.cambiar_contrasena(actual, nueva, conf)
        if not ok:
            mostrar_aviso(msg, "error")
            self.in_actual.focus = True
            return
        for campo in (self.in_actual, self.in_nueva, self.in_conf):
            campo.text = ""
        mostrar_aviso(msg or "Contraseña actualizada")
        if self.al_actualizar:
            self.al_actualizar()

    def actualizar_tema(self, *args):
        self.lbl_sub.color = tema.texto_secundario
        self._redibujar_icono_candado(self.caja_icono)
        self.lbl_candado.color = tema.primario
        self.lbl_tit_card.color = tema.texto_principal
        for lbl in self.etiquetas_input:
            lbl.color = tema.texto_atenuado
        self.in_actual._al_cambiar_tema()
        self.in_nueva._al_cambiar_tema()
        self.in_conf._al_cambiar_tema()
        self.lbl_pautas.color = tema.texto_atenuado
        self._redibujar_btn_contorno(self.btn_cancelar)
        self.btn_cancelar.color = tema.texto_secundario
        self.btn_actualizar._actualizar_fondo()
