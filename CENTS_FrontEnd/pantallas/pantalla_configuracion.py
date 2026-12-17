"""
CENTS - Pantalla de Configuración
Pestañas de Mi Perfil (datos en solo lectura), Notificaciones y Privacidad; Moneda, Idioma y conmutador reactivo de Modo Claro y Oscuro.
"""

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.properties import BooleanProperty
from kivy.core.window import Window
from kivy.metrics import dp
from tema import tema
from estado_app import estado
from iconos import con_icono, glifo
from efectos import aplicar_efecto_boton
from componentes.tarjetas import TarjetaBase, BotonPrimario, EntradaTexto, AvatarCircular, BotonPildora
from pantallas.paneles_configuracion import PanelNotificaciones, PanelPrivacidad

# Opciones de apariencia (texto + icono). Se comparan por igualdad, por eso son constantes.
TEMA_CLARO = con_icono("Claro", "weather-sunny")
TEMA_OSCURO = con_icono("Oscuro", "weather-night")

class BotonSubPestana(ButtonBehavior, BoxLayout):
    es_activo = BooleanProperty(False)
    
    def __init__(self, titulo="", subtitulo="", activo=False, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            height=54,
            padding=[16, 6, 12, 6],
            spacing=2,
            **kwargs
        )
        self.titulo_tab = titulo
        self.subtitulo_tab = subtitulo
        self.es_activo = activo
        
        self.lbl_t = Label(
            text=f"[b]{self.titulo_tab}[/b]",
            markup=True,
            font_size="13sp",
            color=tema.primario if self.es_activo else tema.texto_principal,
            halign="left"
        )
        self.lbl_t.bind(size=self.lbl_t.setter('text_size'))
        self.add_widget(self.lbl_t)
        
        self.lbl_s = Label(
            text=self.subtitulo_tab,
            font_size="11sp",
            color=tema.texto_atenuado,
            halign="left"
        )
        self.lbl_s.bind(size=self.lbl_s.setter('text_size'))
        self.add_widget(self.lbl_s)
        
        self.bind(pos=self._actualizar_fondo, size=self._actualizar_fondo, state=self._actualizar_fondo, es_activo=self._actualizar_fondo)
        aplicar_efecto_boton(self, radio=8)
        tema.enlazar_modo(self._actualizar_fondo)
        self._actualizar_fondo()
        
    def _actualizar_fondo(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            if self.es_activo:
                Color(*tema.fondo_resaltado)
                RoundedRectangle(pos=self.pos, size=self.size, radius=[8])
                Color(*tema.primario)
                RoundedRectangle(pos=(self.x, self.y + 6), size=(4, self.height - 12), radius=[2])
                self.lbl_t.color = tema.primario
            else:
                if self.state == 'down':
                    Color(*tema.fondo_sutil)
                    RoundedRectangle(pos=self.pos, size=self.size, radius=[8])
                else:
                    Color(0, 0, 0, 0)
                    RoundedRectangle(pos=self.pos, size=self.size, radius=[8])
                self.lbl_t.color = tema.texto_principal
        self.lbl_s.color = tema.texto_atenuado

    def actualizar_tema(self):
        self._actualizar_fondo()

class CampoInformativo(BoxLayout):
    """Campo de solo lectura: muestra un dato con un candado y no se puede editar."""
    def __init__(self, texto="", **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=42, padding=[14, 0, 12, 0], spacing=8, **kwargs)
        self.lbl = Label(text=texto, font_size="13sp", color=tema.texto_principal, halign="left", valign="middle", shorten=True, shorten_from="right")
        self.lbl.bind(size=self.lbl.setter("text_size"))
        self.ico = Label(text=glifo("lock-outline"), font_name="Icons", font_size="15sp", color=tema.texto_atenuado, size_hint=(None, 1), width=18)
        self.add_widget(self.lbl)
        self.add_widget(self.ico)
        self.bind(pos=self._dibujar, size=self._dibujar)
        self._dibujar()
        
    def _dibujar(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*tema.fondo_sutil)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[8])
            Color(*tema.borde)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, 8), width=1)
            
    def establecer_texto(self, texto):
        self.lbl.text = texto
        
    def actualizar_tema(self):
        self.lbl.color = tema.texto_principal
        self.ico.color = tema.texto_atenuado
        self._dibujar()

class VistaConfiguracion(ScrollView):
    def __init__(self, al_aplicar=None, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.al_aplicar = al_aplicar
        self.moneda_seleccionada = estado.usuario_actual.get("moneda", "USD ($)")
        self.idioma_seleccionado = estado.usuario_actual.get("idioma", "Español (ES)")
        self.tema_seleccionado = TEMA_CLARO if tema.modo == "claro" else TEMA_OSCURO
        self.etiquetas_campo = []
        self._ignorando_refrescar = False
        self._construir_ui()
        
    def _construir_ui(self):
        self.raiz_cfg = raiz = BoxLayout(
            orientation="horizontal",
            spacing=dp(16),
            padding=[dp(16), dp(16), dp(16), dp(16)],
            size_hint_y=None
        )
        raiz.bind(minimum_height=raiz.setter('height'))
        
        # 1. Pestañas de subnavegación izquierda
        self.tarjeta_sub = tarjeta_sub = TarjetaBase(orientation="vertical", padding=[dp(12), dp(12), dp(12), dp(12)], spacing=dp(4), size_hint=(None, None), width=dp(230), pos_hint={"top": 1})
        tarjeta_sub.bind(minimum_height=tarjeta_sub.setter('height'))
        
        pestanas = [
            ("Mi perfil", "Datos personales", True),
            ("Notificaciones", "Alertas y recordatorios", False),
            ("Privacidad", "Datos y permisos", False),
        ]
        
        self.botones_subpestanas = []
        for t, s, act in pestanas:
            btn = BotonSubPestana(titulo=t, subtitulo=s, activo=act)
            btn.bind(on_release=lambda b, tit=t: self._seleccionar_subpestana(tit))
            self.botones_subpestanas.append(btn)
            tarjeta_sub.add_widget(btn)
            
        raiz.add_widget(tarjeta_sub)
        
        # 2. Contenido Derecho
        contenido_der = BoxLayout(orientation="vertical", spacing=18, size_hint_x=1, size_hint_y=None)
        contenido_der.bind(minimum_height=contenido_der.setter('height'))
        
        # Tarjeta 1: Información del perfil
        self.tarjeta1 = TarjetaBase(orientation="vertical", padding=[24, 20, 24, 20], spacing=16, size_hint_y=None)
        self.tarjeta1.bind(minimum_height=self.tarjeta1.setter('height'))
        
        c1_enc = BoxLayout(orientation="vertical", spacing=2, size_hint_y=None, height=40)
        self.lbl_c1_t = Label(text="[b]Información del perfil[/b]", markup=True, font_size="16sp", color=tema.texto_principal, halign="left")
        self.lbl_c1_t.bind(size=self.lbl_c1_t.setter('text_size'))
        self.lbl_c1_s = Label(text="Estos son los datos asociados a tu cuenta.", font_size="12sp", color=tema.texto_atenuado, halign="left")
        self.lbl_c1_s.bind(size=self.lbl_c1_s.setter('text_size'))
        c1_enc.add_widget(self.lbl_c1_t)
        c1_enc.add_widget(self.lbl_c1_s)
        self.tarjeta1.add_widget(c1_enc)
        
        # Foto de perfil con AvatarCircular centrado
        self.lbl_fp = Label(text="Foto de perfil", font_size="11sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=18, halign="left")
        self.lbl_fp.bind(size=self.lbl_fp.setter('text_size'))
        self.tarjeta1.add_widget(self.lbl_fp)
        
        fila_foto = BoxLayout(orientation="horizontal", spacing=14, size_hint_y=None, height=54)
        self.avatar_foto = AvatarCircular(usuario=True, texto="SG", diametro=48, color_fondo=[0.25, 0.45, 0.90, 1], pos_hint={"center_y": 0.5})
        fila_foto.add_widget(self.avatar_foto)
        
        self.lbl_tam = Label(text="Tu foto, nombre y correo se editan desde tu perfil (arriba a la derecha).", font_size="11sp", color=tema.texto_atenuado, size_hint_x=1, halign="left", valign="middle")
        self.lbl_tam.bind(size=self.lbl_tam.setter('text_size'))
        fila_foto.add_widget(self.lbl_tam)
        self.tarjeta1.add_widget(fila_foto)
        
        # Nombre completo y correo (solo se visualizan)
        self.fila_campos = fila_campos = BoxLayout(orientation="horizontal", spacing=dp(16), size_hint_y=None, height=dp(66))
        u = estado.usuario_actual
        col_nc = BoxLayout(orientation="vertical", spacing=4)
        col_nc.add_widget(self._crear_etiqueta("NOMBRE COMPLETO"))
        self.campo_nombre = CampoInformativo(f"{u.get('primer_nombre', '')} {u.get('apellido', '')}".strip())
        col_nc.add_widget(self.campo_nombre)
        fila_campos.add_widget(col_nc)
        
        col_em = BoxLayout(orientation="vertical", spacing=4)
        col_em.add_widget(self._crear_etiqueta("CORREO ELECTRÓNICO"))
        self.campo_correo = CampoInformativo(u.get("correo", ""))
        col_em.add_widget(self.campo_correo)
        fila_campos.add_widget(col_em)
        self.tarjeta1.add_widget(fila_campos)
        estado.bind(usuario_actual=self._refrescar_datos)
        
        # Moneda e Idioma con BotonPildora
        fila_pildoras = BoxLayout(orientation="horizontal", spacing=16, size_hint_y=None, height=66)
        self.fila_pildoras = fila_pildoras
        
        col_mon = BoxLayout(orientation="vertical", spacing=6)
        col_mon.add_widget(self._crear_etiqueta("MONEDA"))
        fila_mon_btn = BoxLayout(orientation="horizontal", spacing=8)
        self.botones_mon = []
        for m in ["USD ($)", "EUR (€)", "MXN (Peso)"]:
            b = BotonPildora(texto=m, activo=(m == self.moneda_seleccionada))
            b.bind(on_release=lambda btn, cur=m: self._seleccionar_moneda(cur))
            self.botones_mon.append((b, m))
            fila_mon_btn.add_widget(b)
        col_mon.add_widget(fila_mon_btn)
        fila_pildoras.add_widget(col_mon)
        
        col_idm = BoxLayout(orientation="vertical", spacing=6)
        col_idm.add_widget(self._crear_etiqueta("IDIOMA"))
        fila_idm_btn = BoxLayout(orientation="horizontal", spacing=8)
        self.botones_idm = []
        for l in ["Español (ES)", "English (EN)", "Português (PT)"]:
            b = BotonPildora(texto=l, activo=(l == self.idioma_seleccionado))
            b.bind(on_release=lambda btn, lng=l: self._seleccionar_idioma(lng))
            self.botones_idm.append((b, l))
            fila_idm_btn.add_widget(b)
        col_idm.add_widget(fila_idm_btn)
        fila_pildoras.add_widget(col_idm)
        
        self.tarjeta1.add_widget(fila_pildoras)
        contenido_der.add_widget(self.tarjeta1)
        
        # Tarjeta 2: Apariencia (Modo Claro y Oscuro)
        self.tarjeta2 = TarjetaBase(orientation="vertical", padding=[24, 20, 24, 20], spacing=14, size_hint_y=None, height=136)
        c2_enc = BoxLayout(orientation="vertical", spacing=2, size_hint_y=None, height=36)
        self.lbl_c2_t = Label(text="[b]Apariencia[/b]", markup=True, font_size="16sp", color=tema.texto_principal, halign="left")
        self.lbl_c2_t.bind(size=self.lbl_c2_t.setter('text_size'))
        self.lbl_c2_s = Label(text="Selecciona cómo quieres ver la aplicación.", font_size="12sp", color=tema.texto_atenuado, halign="left")
        self.lbl_c2_s.bind(size=self.lbl_c2_s.setter('text_size'))
        c2_enc.add_widget(self.lbl_c2_t)
        c2_enc.add_widget(self.lbl_c2_s)
        self.tarjeta2.add_widget(c2_enc)
        
        fila_tema = BoxLayout(orientation="horizontal", spacing=12, size_hint_y=None, height=40)
        self.botones_tema = []
        for opt in [TEMA_CLARO, TEMA_OSCURO]:
            b = BotonPildora(texto=opt, markup=True, activo=(opt == self.tema_seleccionado), size_hint_x=0.5)
            b.bind(on_release=lambda btn, t=opt: self._seleccionar_tema(t))
            self.botones_tema.append((b, opt))
            fila_tema.add_widget(b)
        self.tarjeta2.add_widget(fila_tema)
        contenido_der.add_widget(self.tarjeta2)
        
        # Botón Guardar
        self.btn_guardar = BotonPrimario(text="Guardar cambios", size_hint=(1, None), height=dp(46))
        self.btn_guardar.bind(on_release=lambda *a: self.guardar())
        contenido_der.add_widget(self.btn_guardar)
        
        # Paneles de cada pestaña: se muestra uno a la vez a la derecha del menú
        self.paneles = {
            "Mi perfil": contenido_der,
            "Notificaciones": PanelNotificaciones(),
            "Privacidad": PanelPrivacidad(),
        }
        self.zona_der = BoxLayout(orientation="vertical", size_hint_y=None)
        self.zona_der.bind(minimum_height=self.zona_der.setter('height'))
        self.zona_der.add_widget(contenido_der)
        raiz.add_widget(self.zona_der)
        self.add_widget(raiz)
        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()

    def _actualizar_responsive(self, *args):
        es_movil = Window.width < dp(700)
        if es_movil:
            self.raiz_cfg.orientation = "vertical"
            self.tarjeta_sub.size_hint_x = 1
            self.fila_campos.orientation = "vertical"
            self.fila_campos.height = dp(138)
        else:
            self.raiz_cfg.orientation = "horizontal"
            self.tarjeta_sub.size_hint_x = None
            self.tarjeta_sub.width = dp(230)
            self.fila_campos.orientation = "horizontal"
            self.fila_campos.height = dp(66)
        
    def _crear_etiqueta(self, texto):
        lbl = Label(text=texto, font_size="11sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=18, halign="left")
        lbl.bind(size=lbl.setter('text_size'))
        self.etiquetas_campo.append(lbl)
        return lbl
        
    def _seleccionar_subpestana(self, titulo):
        for btn in self.botones_subpestanas:
            btn.es_activo = (btn.titulo_tab == titulo)
        panel = self.paneles[titulo]
        if panel.parent is not self.zona_der:
            self.zona_der.clear_widgets()
            self.zona_der.add_widget(panel)
        self.scroll_y = 1
            
    def _redibujar_btn_contorno(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == 'down':
                Color(*tema.fondo_sutil)
            else:
                Color(0, 0, 0, 0)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[8])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, 8), width=1)
            
    def _seleccionar_moneda(self, moneda):
        self.moneda_seleccionada = moneda
        for b, m in self.botones_mon:
            b.activo = (m == moneda)
            
    def _seleccionar_idioma(self, idioma):
        self.idioma_seleccionado = idioma
        for b, l in self.botones_idm:
            b.activo = (l == idioma)
            
    def _seleccionar_tema(self, opcion_tema):
        self.tema_seleccionado = opcion_tema
        
        # 1. Aplicar cambio de tema global sin perder moneda/idioma sin guardar
        self._ignorando_refrescar = True
        try:
            if "oscuro" in opcion_tema.lower():
                tema.cambiar_tema("oscuro")
                estado.cambiar_tema("oscuro")
            else:
                tema.cambiar_tema("claro")
                estado.cambiar_tema("claro")
        finally:
            self._ignorando_refrescar = False
            
        # 2. Actualizar estado activo de las píldoras de tema
        for b, t in self.botones_tema:
            b.activo = (t == opcion_tema)
            
    def actualizar_tema(self, *args):
        self.tema_seleccionado = TEMA_OSCURO if tema.modo == "oscuro" else TEMA_CLARO
        for b in self.botones_subpestanas:
            b.actualizar_tema()
        self.lbl_c1_t.color = tema.texto_principal
        self.lbl_c1_s.color = tema.texto_atenuado
        self.lbl_fp.color = tema.texto_atenuado
        self.lbl_tam.color = tema.texto_atenuado
        for lbl in self.etiquetas_campo:
            lbl.color = tema.texto_atenuado
        self.campo_nombre.actualizar_tema()
        self.campo_correo.actualizar_tema()
        for b, m in self.botones_mon:
            b.activo = (m == self.moneda_seleccionada)
            b._actualizar_fondo()
        for b, l in self.botones_idm:
            b.activo = (l == self.idioma_seleccionado)
            b._actualizar_fondo()
        self.lbl_c2_t.color = tema.texto_principal
        self.lbl_c2_s.color = tema.texto_atenuado
        for b, t in self.botones_tema:
            b.activo = (t == self.tema_seleccionado)
            b._actualizar_fondo()
        self.btn_guardar._actualizar_fondo()
        for nombre in ("Notificaciones", "Privacidad"):
            self.paneles[nombre].actualizar_tema()
        
    def _refrescar_datos(self, *args):
        if self._ignorando_refrescar:
            return
        u = estado.usuario_actual
        self.campo_nombre.establecer_texto(f"{u.get('primer_nombre', '')} {u.get('apellido', '')}".strip())
        self.campo_correo.establecer_texto(u.get("correo", ""))
        self.avatar_foto.establecer_texto(u.get("iniciales", "U")[:2])
        self._seleccionar_moneda(u.get("moneda", self.moneda_seleccionada))
        self._seleccionar_idioma(u.get("idioma", self.idioma_seleccionado))
        tema_u = u.get("tema", estado.nombre_tema)
        self.tema_seleccionado = TEMA_OSCURO if tema_u == "oscuro" else TEMA_CLARO
        for b, t in self.botones_tema:
            b.activo = (t == self.tema_seleccionado)
        
    def tiene_cambios_pendientes(self):
        u = estado.usuario_actual
        return self.moneda_seleccionada != u.get("moneda", "USD ($)") or self.idioma_seleccionado != u.get("idioma", "Español (ES)")
        
    def descartar_cambios(self):
        """Vuelve las selecciones de moneda e idioma a lo último que se guardó."""
        u = estado.usuario_actual
        self._seleccionar_moneda(u.get("moneda", "USD ($)"))
        self._seleccionar_idioma(u.get("idioma", "Español (ES)"))
        
    def guardar(self):
        """Guarda moneda e idioma en el backend y los aplica a toda la app."""
        moneda = self.moneda_seleccionada
        idioma = self.idioma_seleccionado
        ok, msg = estado.actualizar_preferencias(moneda=moneda, idioma=idioma, sincrono=True)
        if not ok:
            from componentes.avisos import mostrar_aviso
            mostrar_aviso(msg, "error")
            return
        if self.al_aplicar:
            self.al_aplicar()
