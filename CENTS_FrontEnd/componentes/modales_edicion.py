"""
CENTS - Ventanas de formulario
- Nuevos:    ModalNuevoGasto, ModalNuevoIngreso, ModalNuevoPresupuesto, ModalNuevaCategoria,
             ModalNuevaInversionFija, ModalNuevaInversionVariable
- Edición:   ModalEditarGasto, ModalEditarIngreso, ModalEditarInversionFija, ModalEditarInversionVariable, ModalEditarLimites

Todas parten de ModalFormulario con ScrollView interno, campos en 1 columna en móvil
y botones fijos abajo para que el teclado de Android no aplaste el contenido.
"""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from datetime import date
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from tema import tema
from estado_app import estado, METODOS_GASTO, METODOS_INGRESO, CATEGORIAS_INGRESO
from iconos import glifo, con_icono
from i18n import a_base, a_moneda
from utilidades import parsear_fecha, formatear_fecha, fecha_a_campo, a_numero
from componentes.tarjetas import EntradaTexto, BotonPrimario, BotonPildora
from componentes.avisos import mostrar_aviso
from componentes.calendario import ModalCalendario
from componentes.selector_foto import elegir_comprobante
from componentes.vista_previa import ver_comprobante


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


def _unicos(*listas):
    vistos = []
    for lista in listas:
        for x in lista:
            if x and x not in vistos:
                vistos.append(x)
    return vistos


def valor_moneda(usd):
    return f"{a_moneda(usd):.2f}"


def hoy_texto():
    h = date.today()
    return f"{h.day:02d}/{h.month:02d}/{h.year}"


class ModalFormulario(ModalView):
    def __init__(
        self,
        titulo,
        subtitulo,
        campos,
        texto_guardar="Guardar cambios",
        al_guardar=None,
        alto=None,
        max_alto_dp=520,
        ratio_alto=0.75,
        font_guardar_sp=12,
        mensaje_ok=None,
        **kwargs,
    ):
        alto_final = min(Window.height * ratio_alto, dp(max_alto_dp))
        super().__init__(
            size_hint=(0.92, None),
            height=alto_final,
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs,
        )
        self._campos = campos
        self._al_guardar_cb = al_guardar
        self._mensaje_ok = mensaje_ok
        self._inputs = {}
        self._valores = {}
        self._pildoras = {}
        self._construir_ui(titulo, subtitulo, texto_guardar, font_guardar_sp)
        self.bind(on_open=self._al_abrir)

    def _construir_ui(self, titulo, subtitulo, texto_guardar, font_guardar_sp):
        contenedor = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        contenedor.bind(pos=lambda w, *a: self._redibujar_tarjeta(w), size=lambda w, *a: self._redibujar_tarjeta(w))

        encabezado = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        encabezado.bind(minimum_height=encabezado.setter("height"))
        lbl_t = _auto_label(titulo, tam_sp=17, color=tema.texto_principal, bold=True)
        lbl_sub = _auto_label(subtitulo, tam_sp=12, color=tema.texto_secundario)
        encabezado.add_widget(lbl_t)
        encabezado.add_widget(lbl_sub)
        contenedor.add_widget(encabezado)

        desplazable = ScrollView(size_hint=(1, 1), do_scroll_x=False, bar_width=dp(4))
        formulario = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=None)
        formulario.bind(minimum_height=formulario.setter("height"))

        es_movil = Window.width < dp(700)
        i = 0
        while i < len(self._campos):
            c = self._campos[i]
            if (
                not es_movil
                and c.get("mitad")
                and i + 1 < len(self._campos)
                and self._campos[i + 1].get("mitad")
            ):
                fila = BoxLayout(orientation="horizontal", spacing=dp(16), size_hint_y=None, height=dp(68))
                fila.add_widget(self._columna(c))
                fila.add_widget(self._columna(self._campos[i + 1]))
                formulario.add_widget(fila)
                i += 2
            else:
                if c.get("tipo") != "archivo":
                    formulario.add_widget(self._crear_etiqueta(c["etiqueta"]))
                formulario.add_widget(self._crear_control(c))
                i += 1

        desplazable.add_widget(formulario)
        contenedor.add_widget(desplazable)

        self.lbl_error = _auto_label("", tam_sp=11.5, color=tema.peligro)
        contenedor.add_widget(self.lbl_error)

        fila_btn = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(44))
        btn_cancelar = Button(
            text="Cancelar",
            font_size=sp(12),
            bold=True,
            background_color=[0, 0, 0, 0],
            color=tema.texto_secundario,
            size_hint=(0.5, None),
            height=dp(44),
        )
        btn_cancelar.bind(pos=lambda w, *a: self._redibujar_btn_contorno(w), size=lambda w, *a: self._redibujar_btn_contorno(w))
        btn_cancelar.bind(on_release=lambda *a: self.dismiss())
        self._redibujar_btn_contorno(btn_cancelar)
        fila_btn.add_widget(btn_cancelar)

        btn_guardar = BotonPrimario(text=texto_guardar, size_hint=(0.5, None), height=dp(44))
        btn_guardar.font_size = sp(font_guardar_sp)
        btn_guardar.bind(on_release=lambda *a: self._guardar())
        fila_btn.add_widget(btn_guardar)

        contenedor.add_widget(fila_btn)
        self.add_widget(contenedor)

    def _crear_etiqueta(self, texto):
        return _auto_label(texto, tam_sp=11, color=tema.texto_atenuado, bold=True)

    def _columna(self, c):
        col = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
        col.bind(minimum_height=col.setter("height"))
        col.add_widget(self._crear_etiqueta(c["etiqueta"]))
        col.add_widget(self._crear_control(c))
        return col

    def _crear_control(self, c):
        tipo = c.get("tipo", "texto")
        if tipo == "opciones":
            return self._crear_opciones(c)
        if tipo == "archivo":
            return self._crear_archivo(c)
        if tipo == "fecha":
            return self._crear_fecha(c)
        return self._crear_entrada(c)

    def _crear_entrada(self, c):
        w = EntradaTexto(text=str(c.get("valor", "")), hint_text=c.get("hint", ""))
        w.bind(on_text_validate=lambda *a: self._guardar())
        self._inputs[c["clave"]] = w
        return w

    def _crear_fecha(self, c):
        caja = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(42))
        w = self._crear_entrada(dict(c, hint=c.get("hint", "dd/mm/aaaa")))
        btn = Button(
            text=glifo("calendar-month-outline"),
            font_name="Icons",
            font_size=sp(20),
            color=tema.primario,
            background_color=[0, 0, 0, 0],
            size_hint=(None, 1),
            width=dp(42),
        )
        btn.bind(pos=lambda b, *a: self._redibujar_btn_contorno(b), size=lambda b, *a: self._redibujar_btn_contorno(b))
        btn.bind(on_release=lambda *a: self._abrir_calendario(w))
        self._redibujar_btn_contorno(btn)
        caja.add_widget(w)
        caja.add_widget(btn)
        return caja

    def _abrir_calendario(self, campo):
        ModalCalendario(
            parsear_fecha(campo.text) or date.today(),
            al_elegir=lambda f: setattr(campo, "text", f"{f.day:02d}/{f.month:02d}/{f.year}"),
        ).open()

    def _crear_archivo(self, c):
        clave = c["clave"]
        self._valores[clave] = c.get("valor", "")
        caja = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(40))
        b = Button(markup=True, font_size=sp(12), bold=True, color=tema.primario, background_color=[0, 0, 0, 0])
        ojo = Button(
            text=glifo("eye-outline"),
            font_name="Icons",
            font_size=sp(20),
            color=tema.primario,
            background_color=[0, 0, 0, 0],
            size_hint=(None, 1),
            width=dp(40),
        )
        for w in (b, ojo):
            w.bind(pos=lambda x, *a: self._redibujar_btn_contorno(x), size=lambda x, *a: self._redibujar_btn_contorno(x))
        ojo.bind(on_release=lambda *a: ver_comprobante(self._valores[clave]))

        def refrescar():
            ruta = self._valores[clave]
            b.text = con_icono(os.path.basename(ruta).replace("[", "(").replace("]", ")") if ruta else c["etiqueta"], "paperclip")
            ojo.opacity = 1 if ruta else 0
            ojo.disabled = not ruta
            self._redibujar_btn_contorno(b)
            self._redibujar_btn_contorno(ojo)

        def elegir(*a):
            ruta = elegir_comprobante()
            if ruta:
                self._valores[clave] = ruta
                refrescar()

        b.bind(on_release=elegir)
        caja.add_widget(b)
        caja.add_widget(ojo)
        refrescar()
        return caja

    def _crear_opciones(self, c):
        clave = c["clave"]
        opciones = list(c["opciones"])
        valor = c.get("valor")
        if valor and valor not in opciones:
            opciones.append(valor)
        self._valores[clave] = valor if valor in opciones else (opciones[0] if opciones else None)
        por_fila = 3 if Window.width < dp(700) else (4 if max(len(o) for o in opciones) <= 11 else 3)
        filas = [opciones[i:i + por_fila] for i in range(0, len(opciones), por_fila)]
        bloque = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None)
        bloque.bind(minimum_height=bloque.setter("height"))
        pildoras = []
        for ops in filas:
            fila = BoxLayout(orientation="horizontal", spacing=dp(6), size_hint_y=None, height=dp(36))
            for op in ops:
                b = BotonPildora(texto=op, activo=(op == self._valores[clave]))
                b.font_size = sp(11)
                b.bind(on_release=lambda w, cl=clave, o=op: self._elegir(cl, o))
                pildoras.append((b, op))
                fila.add_widget(b)
            for _ in range(por_fila - len(ops)):
                fila.add_widget(Widget())
            bloque.add_widget(fila)
        self._pildoras[clave] = pildoras
        return bloque

    def _elegir(self, clave, opcion):
        self._valores[clave] = opcion
        for b, o in self._pildoras[clave]:
            b.activo = (o == opcion)

    def _redibujar_tarjeta(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(16)])

    def _redibujar_btn_contorno(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, dp(8)), width=1)

    def _al_abrir(self, *args):
        primero = next(iter(self._inputs.values()), None)
        if primero is not None:
            Clock.schedule_once(lambda dt: setattr(primero, "focus", True), 0.1)

    def _error(self, mensaje, widget=None):
        self.lbl_error.text = mensaje
        if widget is not None:
            widget.focus = True

    def validar(self, datos):
        return None

    def _guardar(self):
        self.lbl_error.text = ""
        datos = {}
        for c in self._campos:
            clave = c["clave"]
            tipo = c.get("tipo", "texto")
            nombre = c.get("nombre", c["etiqueta"].capitalize())
            if tipo in ("opciones", "archivo"):
                datos[clave] = self._valores.get(clave)
                continue
            w = self._inputs[clave]
            txt = w.text.strip()
            if not txt:
                if c.get("opcional"):
                    datos[clave] = c.get("vacio", "")
                    continue
                return self._error(f"Completa el campo «{nombre}».", w)
            if tipo in ("numero", "entero"):
                try:
                    valor = a_numero(txt)
                except ValueError:
                    return self._error(f"«{nombre}» debe ser un número.", w)
                minimo = c.get("minimo", 0.01)
                if valor < minimo:
                    msg = f"«{nombre}» debe ser mayor que 0." if minimo > 0 else f"«{nombre}» no puede ser negativo."
                    return self._error(msg, w)
                if tipo == "entero":
                    if valor != int(valor):
                        return self._error(f"«{nombre}» debe ser un número entero.", w)
                    valor = int(valor)
                elif c.get("moneda"):
                    valor = a_base(valor)
                datos[clave] = valor
            elif tipo == "fecha":
                d = parsear_fecha(txt)
                if d is None:
                    return self._error("La fecha no es válida. Usa el formato dd/mm/aaaa.", w)
                datos[clave] = formatear_fecha(d)
            else:
                datos[clave] = txt
        extra = self.validar(datos)
        if extra:
            return self._error(extra, next(iter(self._inputs.values()), None))
        if self._al_guardar_cb:
            self._al_guardar_cb(datos)
        if self._mensaje_ok:
            mostrar_aviso(self._mensaje_ok)
        self.dismiss()


def _campo_monto(valor_usd=None, etiqueta="MONTO ($)", nombre="Monto", **extra):
    return dict(
        {
            "clave": "monto",
            "etiqueta": etiqueta,
            "tipo": "numero",
            "moneda": True,
            "hint": "0.00",
            "nombre": nombre,
            "valor": valor_moneda(valor_usd) if valor_usd is not None else "",
        },
        **extra,
    )


def _campo_fecha(texto=None, **extra):
    return dict(
        {
            "clave": "fecha",
            "etiqueta": "FECHA",
            "tipo": "fecha",
            "valor": fecha_a_campo(texto) if texto else hoy_texto(),
            "hint": "dd/mm/aaaa",
            "nombre": "Fecha",
        },
        **extra,
    )


# ======================================================================= nuevos
class ModalNuevoGasto(ModalFormulario):
    def __init__(self, al_guardar=None, **kwargs):
        cats = _unicos(estado.categorias)
        campos = [
            _campo_monto(),
            {"clave": "descripcion", "etiqueta": "DESCRIPCIÓN / CONCEPTO", "tipo": "texto", "hint": "Ej. Compra de supermercado", "nombre": "Descripción"},
            {"clave": "categoria", "etiqueta": "CATEGORÍA", "tipo": "opciones", "valor": "Alimentación" if "Alimentación" in cats else (cats[0] if cats else None), "opciones": cats},
            {"clave": "metodo", "etiqueta": "MÉTODO DE PAGO", "tipo": "opciones", "valor": "Tarjeta", "opciones": _unicos(METODOS_GASTO)},
            _campo_fecha(),
            {"clave": "notas", "etiqueta": "NOTAS (OPCIONAL)", "tipo": "texto", "opcional": True, "hint": "Añade algún detalle sobre este gasto..."},
            {"clave": "comprobante", "etiqueta": "Adjuntar comprobante (opcional)  ·  PNG, JPG o PDF", "tipo": "archivo"},
        ]
        super().__init__("Nuevo gasto", "Completa los datos para registrar tu movimiento.", campos, texto_guardar="Guardar gasto",
                         al_guardar=self._aplicar, mensaje_ok="Gasto guardado", **kwargs)
        self._despues = al_guardar

    def _aplicar(self, d):
        estado.agregar_gasto(d["descripcion"], d["monto"], d["categoria"], d["metodo"], d["fecha"], comprobante=d.get("comprobante") or "", notas=d.get("notas") or "")
        if self._despues:
            self._despues()


class ModalNuevoIngreso(ModalFormulario):
    def __init__(self, al_guardar=None, **kwargs):
        campos = [
            _campo_monto(),
            {"clave": "descripcion", "etiqueta": "DESCRIPCIÓN", "tipo": "texto", "hint": "Ej. Pago mensual, Trabajo extra...", "nombre": "Descripción"},
            {"clave": "categoria", "etiqueta": "CATEGORÍA", "tipo": "opciones", "valor": "Salario", "opciones": _unicos(CATEGORIAS_INGRESO)},
            {"clave": "metodo", "etiqueta": "MÉTODO DE COBRO", "tipo": "opciones", "valor": "Transferencia", "opciones": _unicos(METODOS_INGRESO)},
            _campo_fecha(),
            {"clave": "notas", "etiqueta": "NOTAS (OPCIONAL)", "tipo": "texto", "opcional": True, "hint": "Añade algún detalle sobre este ingreso..."},
            {"clave": "comprobante", "etiqueta": "Adjuntar comprobante (opcional)  ·  PNG, JPG o PDF", "tipo": "archivo"},
        ]
        super().__init__("Nuevo ingreso", "Completa los datos para registrar tu nuevo ingreso.", campos, texto_guardar="Guardar ingreso",
                         al_guardar=self._aplicar, mensaje_ok="Ingreso guardado", **kwargs)
        self._despues = al_guardar

    def _aplicar(self, d):
        estado.agregar_ingreso(d["descripcion"], d["monto"], d["categoria"], d["metodo"], d["fecha"], comprobante=d.get("comprobante") or "", notas=d.get("notas") or "")
        if self._despues:
            self._despues()


class ModalNuevoPresupuesto(ModalFormulario):
    def __init__(self, al_guardar=None, **kwargs):
        cats = _unicos(estado.categorias)
        campos = [
            {"clave": "nombre", "etiqueta": "NOMBRE DEL PRESUPUESTO", "tipo": "texto", "hint": "Ej. Presupuesto de alimentación", "nombre": "Nombre"},
            {"clave": "categoria", "etiqueta": "CATEGORÍA", "tipo": "opciones", "valor": cats[0] if cats else None, "opciones": cats},
            _campo_monto(None, "MONTO LÍMITE ($)", "Monto límite", clave="limite"),
            {"clave": "descripcion", "etiqueta": "DESCRIPCIÓN (OPCIONAL)", "tipo": "texto", "opcional": True, "hint": "Añade algún detalle..."},
        ]
        super().__init__("Nuevo presupuesto", "Crea un límite de gasto para organizar mejor tu dinero.", campos, texto_guardar="Crear presupuesto",
                         al_guardar=self._aplicar, mensaje_ok="Presupuesto creado", **kwargs)
        self._despues = al_guardar

    def validar(self, datos):
        if estado.existe_presupuesto(datos["categoria"]):
            return "Ese presupuesto ya existe para esa categoría."
        return None

    def _aplicar(self, d):
        estado.agregar_presupuesto(d["nombre"], d["limite"], d["categoria"])
        if self._despues:
            self._despues()


class ModalNuevaCategoria(ModalFormulario):
    def __init__(self, al_guardar=None, **kwargs):
        campos = [
            {"clave": "nombre", "etiqueta": "NOMBRE DE LA CATEGORÍA", "tipo": "texto", "hint": "Ej. Mascotas", "nombre": "Nombre"},
            _campo_monto(None, "LÍMITE MENSUAL ($)  ·  OPCIONAL", "Límite mensual", clave="limite", opcional=True, vacio=0.0, hint="Ej. 120.00 (crea también su presupuesto)"),
        ]
        super().__init__(
            "Nueva categoría",
            "Organiza tus gastos con una categoría propia.",
            campos,
            texto_guardar="Guardar categoría",
            al_guardar=self._aplicar,
            max_alto_dp=420,
            ratio_alto=0.70,
            font_guardar_sp=11.5,
            mensaje_ok="Categoría creada",
            **kwargs,
        )
        self._despues = al_guardar

    def validar(self, datos):
        if estado.existe_categoria(datos["nombre"]):
            return "Ya existe una categoría con ese nombre."
        return None

    def _aplicar(self, datos):
        estado.agregar_categoria(datos["nombre"], datos.get("limite") or 0.0)
        if self._despues:
            self._despues()


class ModalNuevaInversionFija(ModalFormulario):
    def __init__(self, al_guardar=None, **kwargs):
        campos = [
            {"clave": "descripcion", "etiqueta": "DESCRIPCIÓN", "tipo": "texto", "hint": "Ej. Póliza de Acumulación", "nombre": "Descripción"},
            {"clave": "entidad", "etiqueta": "ENTIDAD", "tipo": "texto", "hint": "Ej. PRODUBANCO, BCE...", "nombre": "Entidad"},
            {"clave": "tasa", "etiqueta": "TASA (%)", "tipo": "texto", "hint": "Ej. 7%", "nombre": "Tasa", "mitad": True},
            {"clave": "dias", "etiqueta": "PLAZO (DÍAS)", "tipo": "entero", "hint": "365", "nombre": "Plazo", "minimo": 1, "mitad": True},
            _campo_monto(None, mitad=True),
            {"clave": "comision", "etiqueta": "COMISIÓN ($)", "tipo": "numero", "moneda": True, "valor": valor_moneda(0.0), "hint": "0.00", "nombre": "Comisión", "minimo": 0, "opcional": True, "vacio": 0.0, "mitad": True},
            _campo_fecha(),
        ]
        super().__init__("Nueva inversión (Renta Fija)", "Registra un certificado, póliza o bono de renta fija.", campos, texto_guardar="Guardar inversión",
                         al_guardar=self._aplicar, mensaje_ok="Inversión guardada", **kwargs)
        self._despues = al_guardar

    def _aplicar(self, datos):
        tasa = datos["tasa"].strip()
        if tasa and not tasa.endswith("%"):
            tasa += "%"
        estado.agregar_inversion_fija(
            datos["descripcion"], datos["entidad"], tasa, str(datos["dias"]),
            datos["monto"], comision=datos.get("comision") or 0.0, fecha=datos["fecha"],
        )
        if self._despues:
            self._despues()


class ModalNuevaInversionVariable(ModalFormulario):
    def __init__(self, al_guardar=None, **kwargs):
        campos = [
            {"clave": "accion", "etiqueta": "ACCIÓN / ACTIVO", "tipo": "texto", "hint": "Ej. APPLE, ETF S&P 500", "nombre": "Acción"},
            {"clave": "broker", "etiqueta": "BROKER", "tipo": "texto", "hint": "Ej. XTB, MERCAPITAL", "nombre": "Broker"},
            {"clave": "costo", "etiqueta": "COSTO UNITARIO ($)", "tipo": "numero", "moneda": True, "hint": "0.00", "nombre": "Costo unitario", "mitad": True},
            {"clave": "cantidad", "etiqueta": "CANTIDAD", "tipo": "entero", "hint": "1", "nombre": "Cantidad", "minimo": 1, "mitad": True},
            _campo_monto(None, "MONTO ($)  ·  OPCIONAL", "Monto", opcional=True, vacio=None, hint="Auto (Costo × Cant.)", mitad=True),
            {"clave": "comision", "etiqueta": "COMISIÓN ($)", "tipo": "numero", "moneda": True, "valor": valor_moneda(0.0), "hint": "0.00", "nombre": "Comisión", "minimo": 0, "opcional": True, "vacio": 0.0, "mitad": True},
            {"clave": "costo_total", "etiqueta": "COSTO TOTAL ($)  ·  OPCIONAL", "tipo": "numero", "moneda": True, "hint": "Auto (Monto + Com.)", "nombre": "Costo total", "minimo": 0, "opcional": True, "vacio": None, "mitad": True},
            _campo_fecha(mitad=True),
        ]
        super().__init__("Nueva inversión (Renta Variable)", "Registra la compra de acciones, ETFs u otros activos.", campos, texto_guardar="Guardar inversión",
                         al_guardar=self._aplicar, mensaje_ok="Inversión guardada", **kwargs)
        self._despues = al_guardar

    def _aplicar(self, datos):
        estado.agregar_inversion_variable(
            datos["accion"], datos["broker"], datos["costo"], datos["cantidad"],
            monto=datos.get("monto"), comision=datos.get("comision") or 0.0,
            costo_total=datos.get("costo_total"), fecha=datos["fecha"],
        )
        if self._despues:
            self._despues()


# ====================================================================== edición
class ModalEditarGasto(ModalFormulario):
    def __init__(self, registro, al_guardar=None, **kwargs):
        campos = [
            _campo_monto(registro["monto"]),
            {"clave": "descripcion", "etiqueta": "DESCRIPCIÓN / CONCEPTO", "tipo": "texto", "valor": registro["descripcion"], "nombre": "Descripción"},
            {"clave": "categoria", "etiqueta": "CATEGORÍA", "tipo": "opciones", "valor": registro["categoria"], "opciones": _unicos(estado.categorias)},
            {"clave": "metodo", "etiqueta": "MÉTODO DE PAGO", "tipo": "opciones", "valor": registro["metodo"], "opciones": _unicos(METODOS_GASTO)},
            _campo_fecha(registro["fecha"]),
            {"clave": "comprobante", "etiqueta": "Adjuntar comprobante (opcional)  ·  PNG, JPG o PDF", "tipo": "archivo", "valor": registro.get("comprobante", "")},
        ]
        super().__init__("Editar gasto", "Modifica los datos y guarda los cambios.", campos, al_guardar=self._aplicar, mensaje_ok="Cambios guardados", **kwargs)
        self._registro = registro
        self._despues = al_guardar

    def _aplicar(self, datos):
        estado.editar_gasto(self._registro["id"], comprobante=datos.pop("comprobante") or "", **datos)
        if self._despues:
            self._despues()


class ModalEditarIngreso(ModalFormulario):
    def __init__(self, registro, al_guardar=None, **kwargs):
        campos = [
            _campo_monto(registro["monto"]),
            {"clave": "descripcion", "etiqueta": "DESCRIPCIÓN", "tipo": "texto", "valor": registro["descripcion"], "nombre": "Descripción"},
            {"clave": "categoria", "etiqueta": "CATEGORÍA", "tipo": "opciones", "valor": registro["categoria"], "opciones": _unicos(CATEGORIAS_INGRESO)},
            {"clave": "metodo", "etiqueta": "MÉTODO DE COBRO", "tipo": "opciones", "valor": registro["metodo"], "opciones": _unicos(METODOS_INGRESO)},
            _campo_fecha(registro["fecha"]),
            {"clave": "comprobante", "etiqueta": "Adjuntar comprobante (opcional)  ·  PNG, JPG o PDF", "tipo": "archivo", "valor": registro.get("comprobante", "")},
        ]
        super().__init__("Editar ingreso", "Modifica los datos y guarda los cambios.", campos, al_guardar=self._aplicar, mensaje_ok="Cambios guardados", **kwargs)
        self._registro = registro
        self._despues = al_guardar

    def _aplicar(self, datos):
        estado.editar_ingreso(self._registro["id"], comprobante=datos.pop("comprobante") or "", **datos)
        if self._despues:
            self._despues()


class ModalEditarInversionFija(ModalFormulario):
    def __init__(self, registro, al_guardar=None, **kwargs):
        campos = [
            {"clave": "descripcion", "etiqueta": "DESCRIPCIÓN", "tipo": "texto", "valor": registro["descripcion"], "nombre": "Descripción"},
            {"clave": "entidad", "etiqueta": "ENTIDAD", "tipo": "texto", "valor": registro["entidad"], "nombre": "Entidad"},
            {"clave": "tasa", "etiqueta": "TASA (%)", "tipo": "texto", "valor": registro["tasa"], "hint": "Ej. 7%", "nombre": "Tasa", "mitad": True},
            {"clave": "dias", "etiqueta": "PLAZO (DÍAS)", "tipo": "entero", "valor": str(registro["dias"]), "hint": "365", "nombre": "Plazo", "minimo": 1, "mitad": True},
            _campo_monto(registro["monto"], mitad=True),
            {"clave": "comision", "etiqueta": "COMISIÓN ($)", "tipo": "numero", "moneda": True, "valor": valor_moneda(registro.get("comision", 0.0)), "hint": "0.00", "nombre": "Comisión", "minimo": 0, "opcional": True, "vacio": 0.0, "mitad": True},
            _campo_fecha(registro["fecha"]),
        ]
        super().__init__("Editar inversión", "Modifica los datos de tu renta fija y guarda los cambios.", campos, al_guardar=self._aplicar, mensaje_ok="Cambios guardados", **kwargs)
        self._registro = registro
        self._despues = al_guardar

    def _aplicar(self, datos):
        datos["dias"] = str(datos["dias"])
        if not datos["tasa"].endswith("%"):
            datos["tasa"] += "%"
        estado.editar_inversion_fija(self._registro["id"], **datos)
        if self._despues:
            self._despues()


class ModalEditarInversionVariable(ModalFormulario):
    def __init__(self, registro, al_guardar=None, **kwargs):
        campos = [
            {"clave": "accion", "etiqueta": "ACCIÓN / ACTIVO", "tipo": "texto", "valor": registro["accion"], "nombre": "Acción"},
            {"clave": "broker", "etiqueta": "BROKER", "tipo": "texto", "valor": registro["broker"], "nombre": "Broker"},
            {"clave": "costo", "etiqueta": "COSTO UNITARIO ($)", "tipo": "numero", "moneda": True, "valor": valor_moneda(registro["costo"]), "hint": "0.00", "nombre": "Costo unitario", "mitad": True},
            {"clave": "cantidad", "etiqueta": "CANTIDAD", "tipo": "entero", "valor": str(registro["cantidad"]), "hint": "1", "nombre": "Cantidad", "minimo": 1, "mitad": True},
            _campo_monto(registro["monto"], mitad=True),
            {"clave": "comision", "etiqueta": "COMISIÓN ($)", "tipo": "numero", "moneda": True, "valor": valor_moneda(registro["comision"]), "hint": "0.00", "nombre": "Comisión", "minimo": 0, "mitad": True},
            {"clave": "costo_total", "etiqueta": "COSTO TOTAL ($)", "tipo": "numero", "moneda": True, "valor": valor_moneda(registro["costo_total"]), "hint": "0.00", "nombre": "Costo total", "minimo": 0, "mitad": True},
            _campo_fecha(registro["fecha"], mitad=True),
        ]
        super().__init__("Editar inversión", "Modifica los datos de tu renta variable y guarda los cambios.", campos, al_guardar=self._aplicar, mensaje_ok="Cambios guardados", **kwargs)
        self._registro = registro
        self._despues = al_guardar

    def _aplicar(self, datos):
        estado.editar_inversion_variable(self._registro["id"], **datos)
        if self._despues:
            self._despues()


class ModalEditarLimites(ModalFormulario):
    def __init__(self, al_guardar=None, **kwargs):
        campos = [
            {
                "clave": p["categoria"],
                "etiqueta": p["categoria"].upper(),
                "tipo": "numero",
                "moneda": True,
                "valor": valor_moneda(p["limite"]),
                "hint": "0.00",
                "nombre": f"Límite de {p['categoria']}",
                "mitad": True,
            }
            for p in estado.presupuestos
        ]
        super().__init__("Editar límites", "Ajusta el límite mensual de cada categoría.", campos, texto_guardar="Guardar límites",
                         al_guardar=self._aplicar, mensaje_ok="Límites actualizados", **kwargs)
        self._despues = al_guardar

    def _aplicar(self, datos):
        estado.editar_limites(datos)
        if self._despues:
            self._despues()
