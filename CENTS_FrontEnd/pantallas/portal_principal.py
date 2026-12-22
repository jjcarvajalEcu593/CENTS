"""
CENTS - Pantalla Portal Principal
Integra la barra lateral fija (MenuLateral), la barra superior dinámica (BarraSuperior)
y el conmutador de pantallas y modales.
"""

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.graphics import Color, Rectangle, Ellipse, RoundedRectangle, Line

from kivy.uix.button import Button
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.metrics import dp
from tema import tema
from estado_app import estado
from iconos import con_icono, glifo
import i18n
import sesion
from servicios import auth as servicio_auth
from componentes.avisos import mostrar_aviso
from componentes.dialogos import ModalDecision
from componentes.barra_lateral import MenuLateral
from componentes.barra_superior import BarraSuperior
from componentes.modales import ModalNuevoGasto, ModalNuevoIngreso, ModalConsejos
from pantallas.pantalla_inicio import VistaInicio
from pantallas.pantalla_ingresos import VistaIngresos
from pantallas.pantalla_gastos import VistaGastos
from pantallas.pantalla_presupuestos import VistaPresupuestos
from pantallas.pantalla_inversiones import VistaInversiones
from pantallas.pantalla_perfil import VistaMiPerfil, VistaEditarPerfil, VistaCambiarContrasena
from pantallas.pantalla_configuracion import VistaConfiguracion


class BotonScrollCircular(ButtonBehavior, Label):
    """Botón flotante compacto para subir o bajar sin tapar contenido."""
    def __init__(self, nombre_icono="chevron-down", al_presionar=None, **kwargs):
        super().__init__(
            text=glifo(nombre_icono),
            font_name="Icons",
            font_size=dp(18),
            color=tema.texto_principal,
            size_hint=(None, None),
            size=(dp(30), dp(34)),
            **kwargs,
        )
        self.bind(pos=self._dibujar, size=self._dibujar, state=self._dibujar)
        tema.enlazar_modo(self._dibujar)
        if al_presionar:
            self.bind(on_release=lambda *a: al_presionar())

    def _dibujar(self, *args):
        self.color = tema.primario if self.state == "down" else tema.texto_principal
        self.canvas.before.clear()
        r, g, b, _ = tema.fondo_tarjeta
        alpha = 0.92 if self.state == "down" else 0.72
        with self.canvas.before:
            Color(r, g, b, alpha)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            br, bg, bb, _ = tema.borde
            Color(br, bg, bb, 0.8)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)), width=1)

class PantallaPortalPrincipal(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.vista_activa_nombre = "inicio"
        self._construir_ui()
        
    def _construir_ui(self):
        self.raiz = FloatLayout()
        with self.raiz.canvas.before:
            Color(*tema.fondo_app)
            Rectangle(pos=self.raiz.pos, size=self.raiz.size)
        self.raiz.bind(pos=lambda w, *a: self._redibujar_raiz(w), size=lambda w, *a: self._redibujar_raiz(w))
        tema.enlazar_modo(self.al_cambiar_modo_global)


    
        # 1. Panel Derecho (Barra Superior + Contenido)
        self.panel_derecho = panel_derecho = BoxLayout(orientation="vertical", size_hint=(1, 1))
        
        self.barra_superior = BarraSuperior()
        self.barra_superior.al_alternar_menu = self.alternar_menu_lateral
        self.barra_superior.al_click_accion = self.manejar_accion_superior
        self.barra_superior.al_click_perfil = lambda: self.navegar_a("perfil")
        panel_derecho.add_widget(self.barra_superior)
        
        # Contenedor de la vista activa con espacio extra abajo
        self.contenedor_vistas = BoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            padding=[0, 0, 0, dp(24)],
        )
        panel_derecho.add_widget(self.contenedor_vistas)
        self.raiz.add_widget(panel_derecho)

        # 2. Barra Lateral Izquierda (flotante en móvil, fija en escritorio)
        self.barra_lateral = MenuLateral()
        self.barra_lateral.al_navegar = self.navegar_a
        self.barra_lateral.al_mostrar_consejos = self.mostrar_dialogo_consejos
        self.barra_lateral.al_cerrar = self.cerrar_menu_lateral
        self.raiz.add_widget(self.barra_lateral)
        self.add_widget(self.raiz)
        self._ancho_barra_lateral = self.barra_lateral.width
        Window.bind(size=self._actualizar_responsive)
        self._actualizar_responsive()
        
        # Instanciar todas las vistas
        self._origen_clave = "perfil"  # a dónde volver después de cambiar la contraseña
        self.vistas = {
            "inicio": VistaInicio(al_ver_todos_los_gastos=lambda: self.navegar_a("gastos")),
            "ingresos": VistaIngresos(),
            "gastos": VistaGastos(),
            "presupuestos": VistaPresupuestos(),
            "inversiones": VistaInversiones(),
            "configuracion": VistaConfiguracion(al_aplicar=self.aplicar_ajustes_globales),
            "perfil": VistaMiPerfil(
                al_editar=lambda: self.navegar_a("editar_perfil"),
                al_cambiar_clave=lambda: self._abrir_cambiar_clave("perfil"),
                al_cerrar_sesion=self.cerrar_sesion,
                al_volver=lambda: self.navegar_a("inicio")
            ),
            "editar_perfil": VistaEditarPerfil(
                al_guardar=lambda: self.navegar_a("perfil"),
                al_cancelar=lambda: self.navegar_a("perfil")
            ),
            "cambiar_contrasena": VistaCambiarContrasena(
                al_actualizar=lambda: self.navegar_a(self._origen_clave),
                al_cancelar=lambda: self.navegar_a(self._origen_clave)
            )
        }

        # Controles flotantes delgados para subir/bajar pegados al borde derecho
        self.caja_scroll = BoxLayout(
            orientation="vertical",
            spacing=dp(4),
            size_hint=(None, None),
            size=(dp(30), dp(72)),
            pos_hint={"right": 0.992, "y": 0.08},
        )
        self.btn_subir = BotonScrollCircular("chevron-up", al_presionar=lambda: self._mover_scroll(0.35))
        self.btn_bajar = BotonScrollCircular("chevron-down", al_presionar=lambda: self._mover_scroll(-0.35))
        self.caja_scroll.add_widget(self.btn_subir)
        self.caja_scroll.add_widget(self.btn_bajar)
        self.raiz.add_widget(self.caja_scroll)

        self.navegar_a("inicio")

    def _mover_scroll(self, delta):
        vista = self.vistas.get(self.vista_activa_nombre)
        if isinstance(vista, ScrollView):
            nuevo_y = max(0.0, min(1.0, vista.scroll_y + delta))
            Animation(scroll_y=nuevo_y, duration=0.18, t="out_quad").start(vista)
    
    def _redibujar_raiz(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_app)
            Rectangle(pos=w.pos, size=w.size)
            
    def al_cambiar_modo_global(self, *args):
        self._redibujar_raiz(self.raiz)
        if hasattr(self, 'barra_lateral') and self.barra_lateral:
            self.barra_lateral.actualizar_tema()
        if hasattr(self, 'barra_superior') and self.barra_superior:
            self.barra_superior.actualizar_tema()
        if hasattr(self, 'vistas'):
            for nombre, vista in self.vistas.items():
                if hasattr(vista, 'actualizar_tema'):
                    try:
                        vista.actualizar_tema()
                    except Exception as e:
                        pass
            
    def navegar_a(self, nombre_vista, forzar=False):
        if nombre_vista not in self.vistas:
            return
        # Si hay idioma/moneda sin guardar en Configuración, preguntar antes de salir
        actual = getattr(self, "vista_activa_nombre", None)
        if not forzar and actual == "configuracion" and nombre_vista != "configuracion" and self.vistas["configuracion"].tiene_cambios_pendientes():
            self._preguntar_guardar(nombre_vista)
            return
            
        self.vista_activa_nombre = nombre_vista
        self.contenedor_vistas.clear_widgets()
        self.contenedor_vistas.add_widget(self.vistas[nombre_vista])

        
        if nombre_vista in ["inicio", "ingresos", "gastos", "presupuestos", "inversiones", "configuracion"]:
            self.barra_lateral.establecer_activo(nombre_vista)
            if Window.width < dp(700):      # <-- AGREGAR ESTO
                self.cerrar_menu_lateral()  # <-- AGREGAR ESTO
            
        # Encabezados y botones de acción
        if nombre_vista == "inicio":
            self.barra_superior.actualizar_encabezado("Panel financiero", "Resumen general de tus finanzas", texto_accion=con_icono("Nuevo gasto", "plus-circle-outline"))
        elif nombre_vista == "ingresos":
            self.barra_superior.actualizar_encabezado("Ingresos", "Registra y analiza tus fuentes de ingresos.", texto_accion=con_icono("Nuevo ingreso", "plus-circle-outline"))
        elif nombre_vista == "gastos":
            self.barra_superior.actualizar_encabezado("Gastos", "Historial completo de tus movimientos.", texto_accion=con_icono("Nuevo gasto", "plus-circle-outline"))
        elif nombre_vista == "presupuestos":
            self.barra_superior.actualizar_encabezado("Presupuestos y categorías", "Controla cuánto puedes gastar en cada área.", texto_accion=None)
        elif nombre_vista == "inversiones":
            self.barra_superior.actualizar_encabezado("Inversiones", "Historial completo de tus movimientos.", texto_accion=None)
        elif nombre_vista == "configuracion":
            self.barra_superior.actualizar_encabezado("Configuración", "Administra tu perfil y tus preferencias.", texto_accion=None)
        elif nombre_vista == "perfil":
            self.barra_superior.actualizar_encabezado("Mi perfil", "Consulta y administra la información de tu cuenta.", texto_accion=None)
        elif nombre_vista == "editar_perfil":
            self.barra_superior.actualizar_encabezado("Editar perfil", "Actualiza la información personal asociada a tu cuenta.", texto_accion=None)
        elif nombre_vista == "cambiar_contrasena":
            self.barra_superior.actualizar_encabezado("Cambiar contraseña", "Actualiza tu contraseña para mantener protegida tu cuenta.", texto_accion=None)
            
    def _preguntar_guardar(self, destino):
        cfg = self.vistas["configuracion"]

        def guardar_y_salir():
            cfg.guardar()
            self.navegar_a(destino, forzar=True)

        def descartar_y_salir():
            cfg.descartar_cambios()
            self.navegar_a(destino, forzar=True)
        dlg = ModalDecision("¿Guardar los cambios?", "Cambiaste el idioma o la moneda y aún no los guardas. ¿Quieres guardarlos antes de salir?",
                            [("Descartar", descartar_y_salir, "contorno"), ("Guardar", guardar_y_salir, "primario")])
        # si se cierra sin decidir, el menú lateral vuelve a marcar Configuración
        dlg.bind(on_dismiss=lambda *a: self.barra_lateral.establecer_activo("configuracion") if self.vista_activa_nombre == "configuracion" else None)
        dlg.open()
        
    def aplicar_ajustes_globales(self):
        """Idioma/moneda guardados: se traduce y convierte toda la app al instante."""
        u = estado.usuario_actual
        i18n.aplicar_ajustes(u.get("idioma"), u.get("moneda"))
        for vista in self.vistas.values():
            if hasattr(vista, "actualizar_tema"):
                vista.actualizar_tema()
        self.vistas["inicio"].actualizar_datos()
        self.vistas["perfil"].refrescar_perfil()
        mostrar_aviso("Cambios guardados")
        
    def _abrir_cambiar_clave(self, origen):
        self._origen_clave = origen
        self.navegar_a("cambiar_contrasena")
        
    def manejar_accion_superior(self):
        if self.vista_activa_nombre in ["inicio", "gastos"]:
            dlg = ModalNuevoGasto(al_guardar=self._al_guardar_gasto)
            dlg.open()
        elif self.vista_activa_nombre == "ingresos":
            dlg = ModalNuevoIngreso(al_guardar=self._al_guardar_ingreso)
            dlg.open()
            
    def _al_guardar_gasto(self):
        self.vistas["inicio"].actualizar_datos()
        self.vistas["gastos"].refrescar_tabla()
        self.vistas["presupuestos"].refrescar_grid()
        
    def _al_guardar_ingreso(self):
        self.vistas["ingresos"].refrescar_tabla()
        
    def on_pre_enter(self, *args):
        if estado.nombre_tema in ("claro", "oscuro") and estado.nombre_tema != tema.modo:
            tema.cambiar_tema(estado.nombre_tema)
        self.vistas["inicio"].actualizar_datos()
        self.vistas["ingresos"].refrescar_tabla()
        self.vistas["gastos"].refrescar_tabla()
        self.vistas["presupuestos"].refrescar_grid()
        self.vistas["inversiones"].refrescar_tablas()
        self.vistas["perfil"].refrescar_perfil()
        if hasattr(self.vistas["editar_perfil"], "refrescar"):
            self.vistas["editar_perfil"].refrescar()
        if hasattr(self.vistas["configuracion"], "_refrescar_datos"):
            self.vistas["configuracion"]._refrescar_datos()

    def mostrar_dialogo_consejos(self):
        dlg = ModalConsejos()
        dlg.open()
        
    def cerrar_sesion(self):
        sesion.limpiar()
        servicio_auth.cerrar_sesion()
        estado.sincronizador = None
        try:
            self.manager.get_screen("login").limpiar()
        except Exception:
            pass
        self.manager.current = "login"
        mostrar_aviso("Sesión cerrada", "info")

    def cerrar_menu_lateral(self):
        ancho = self._ancho_barra_lateral or dp(250)
        if not self._menu_esta_abierto():
            return
        Animation(x=-ancho, opacity=0, duration=0.18, t="out_quad").start(self.barra_lateral)
        self.barra_superior.actualizar_icono_menu(False)
        # En escritorio expande el panel derecho para ocupar toda la pantalla
        if Window.width >= dp(700):
            Animation(x=0, width=Window.width, duration=0.18, t="out_quad").start(self.panel_derecho)

    def _menu_esta_abierto(self):
        return self.barra_lateral.x >= -dp(10) and self.barra_lateral.opacity > 0.5

    def alternar_menu_lateral(self):
        ancho = self._ancho_barra_lateral or dp(250)
        abierto = self._menu_esta_abierto()
        if abierto:
            self.cerrar_menu_lateral()
        else:
            self.barra_lateral.width = ancho
            Animation(x=0, opacity=1, duration=0.18, t="out_quad").start(self.barra_lateral)
            self.barra_superior.actualizar_icono_menu(True)
            # En escritorio recorre el panel derecho para no quedar tapado
            if Window.width >= dp(700):
                Animation(
                    x=ancho,
                    width=max(dp(300), Window.width - ancho),
                    duration=0.18,
                    t="out_quad",
                ).start(self.panel_derecho)

    def on_touch_down(self, touch):
        # Si estamos en móvil, el menú está abierto y se toca fuera de la barra lateral, se cierra
        es_movil = Window.width < dp(700)
        if es_movil and self._menu_esta_abierto():
            if not self.barra_lateral.collide_point(*touch.pos):
                self.cerrar_menu_lateral()
                return True
        return super().on_touch_down(touch)
    
    def _actualizar_responsive(self, *args):
        es_movil = Window.width < dp(700)
        ancho = self._ancho_barra_lateral or dp(250)
        if es_movil:
            self.panel_derecho.pos = (0, 0)
            self.panel_derecho.size_hint = (1, 1)
            self.barra_lateral.width = ancho
            self.barra_lateral.x = -ancho
            self.barra_lateral.opacity = 0
            self.barra_superior.actualizar_icono_menu(False)
        else:
            self.barra_lateral.width = ancho
            self.barra_lateral.x = 0
            self.barra_lateral.opacity = 1
            self.panel_derecho.x = ancho
            self.panel_derecho.size_hint = (None, 1)
            self.panel_derecho.width = max(dp(300), Window.width - ancho)
