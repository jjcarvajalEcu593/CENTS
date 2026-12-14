"""
CENTS - Sincronizador con el backend Flask + SQLite.
`estado` (memoria reactiva de la interfaz) notifica cada cambio mediante `estado.sincronizador.enviar(operacion, datos)`.
Si `CENTS_API_URL` está definida, `activar_datos` conecta `estado` con el backend y sincroniza los IDs reales de SQLite.
"""
import threading
import urllib.parse

from servicios.api_cliente import api, ErrorServicio
from servicios.config import usa_api
from servicios.tareas import ejecutar_async


class SincronizadorAPI:
    def __init__(self, estado=None, al_error=None):
        self.estado = estado
        self.al_error = al_error
        self._lock = threading.Lock()
        self._ids_reales = {}

    def _resolver_id(self, coleccion, raw_id):
        return self._ids_reales.get((coleccion, raw_id), raw_id)

    def _aplicar_resumen_dashboard(self, est, dash, pres_resp=None):
        if isinstance(dash, dict):
            est.total_gastado = float(dash.get("total_gastado", est.total_gastado))
            est.presupuesto_total = float(dash.get("presupuesto_total", est.presupuesto_total))
            est.gasto_promedio_diario = float(dash.get("gasto_promedio_diario", est.gasto_promedio_diario))
            est.gastos_por_categoria_api = list(dash.get("gastos_por_categoria", []))
            est.historial_mensual_api = list(dash.get("historial_mensual", []))
            est.mayor_categoria_api = str(dash.get("mayor_categoria", ""))
            est.mayor_categoria_pct_api = int(dash.get("mayor_categoria_porcentaje", 0))
            est.variacion_mes_api = dash.get("variacion_mes_anterior_pct")
        if isinstance(pres_resp, dict):
            est.presupuesto_total = float(pres_resp.get("presupuesto_total", est.presupuesto_total))
            est.total_gastado = float(pres_resp.get("total_gastado", est.total_gastado))
            est.presupuestos = list(pres_resp.get("presupuestos", est.presupuestos))
            if "categorias" in pres_resp:
                est.categorias = list(pres_resp.get("categorias", est.categorias))

    def _aplicar_resumen_ingresos(self, est, resumen):
        if isinstance(resumen, dict):
            est.total_ingresado = float(resumen.get("total_ingresado", est.total_ingresado))
            est.ingreso_promedio_diario = float(resumen.get("ingreso_promedio_diario", est.ingreso_promedio_diario))
            est.ingreso_mes_actual = float(resumen.get("ingreso_mes_actual", est.ingreso_mes_actual))

    def enviar(self, operacion, datos):
        datos_copia = dict(datos or {})
        est = self.estado

        def ejecutar():
            with self._lock:
                return self._despachar(operacion, datos_copia, est)

        def listo(res):
            if res is not None and est is not None:
                self._aplicar_respuesta(operacion, datos_copia, res, est)

        ejecutar_async(ejecutar, al_terminar=listo, al_error=self._error)

    def enviar_sincrono(self, operacion, datos):
        """Ejecuta una operación síncronamente contra el backend (útil en formularios que validan respuesta)."""
        datos_copia = dict(datos or {})
        with self._lock:
            res = self._despachar(operacion, datos_copia, self.estado)
        if res is not None and self.estado is not None:
            self._aplicar_respuesta(operacion, datos_copia, res, self.estado)
        return res

    def _despachar(self, operacion, datos, est):
        if operacion == "crear_gasto":
            local_id = datos.get("id")
            payload = {
                "descripcion": datos["descripcion"],
                "monto": float(datos["monto"]),
                "categoria": datos.get("categoria", "Alimentación"),
                "metodo": datos.get("metodo", "Tarjeta"),
                "fecha": datos.get("fecha"),
                "notas": datos.get("notas", ""),
                "comprobante": datos.get("comprobante") or None,
            }
            creado = api.post("/gastos", payload)
            if isinstance(creado, dict) and local_id is not None and "id" in creado:
                self._ids_reales[("gastos", local_id)] = creado["id"]
            return {
                "creado": creado,
                "dash": api.get("/dashboard"),
                "pres": api.get("/presupuestos"),
            }

        if operacion == "editar_gasto":
            gid = self._resolver_id("gastos", datos["id"])
            payload = {
                "descripcion": datos.get("descripcion"),
                "monto": float(datos["monto"]) if datos.get("monto") is not None else None,
                "categoria": datos.get("categoria"),
                "metodo": datos.get("metodo"),
                "fecha": datos.get("fecha"),
                "notas": datos.get("notas", ""),
                "comprobante": datos.get("comprobante") or None,
            }
            actualizado = api.put(f"/gastos/{gid}", payload)
            return {
                "actualizado": actualizado,
                "dash": api.get("/dashboard"),
                "pres": api.get("/presupuestos"),
            }

        if operacion == "eliminar_gasto":
            gid = self._resolver_id("gastos", datos["id"])
            api.delete(f"/gastos/{gid}")
            return {
                "dash": api.get("/dashboard"),
                "pres": api.get("/presupuestos"),
            }

        if operacion == "crear_ingreso":
            local_id = datos.get("id")
            payload = {
                "descripcion": datos["descripcion"],
                "monto": float(datos["monto"]),
                "categoria": datos.get("categoria", "Salario"),
                "metodo": datos.get("metodo", "Transferencia"),
                "fecha": datos.get("fecha"),
                "notas": datos.get("notas", ""),
                "comprobante": datos.get("comprobante") or None,
            }
            creado = api.post("/ingresos", payload)
            if isinstance(creado, dict) and local_id is not None and "id" in creado:
                self._ids_reales[("ingresos", local_id)] = creado["id"]
            return {
                "creado": creado,
                "resumen": api.get("/ingresos/resumen"),
            }

        if operacion == "editar_ingreso":
            iid = self._resolver_id("ingresos", datos["id"])
            payload = {
                "descripcion": datos.get("descripcion"),
                "monto": float(datos["monto"]) if datos.get("monto") is not None else None,
                "categoria": datos.get("categoria"),
                "metodo": datos.get("metodo"),
                "fecha": datos.get("fecha"),
                "notas": datos.get("notas", ""),
                "comprobante": datos.get("comprobante") or None,
            }
            actualizado = api.put(f"/ingresos/{iid}", payload)
            return {
                "actualizado": actualizado,
                "resumen": api.get("/ingresos/resumen"),
            }

        if operacion == "eliminar_ingreso":
            iid = self._resolver_id("ingresos", datos["id"])
            api.delete(f"/ingresos/{iid}")
            return {"resumen": api.get("/ingresos/resumen")}

        if operacion == "crear_inversion_fija":
            local_id = datos.get("id")
            payload = {
                "descripcion": datos["descripcion"],
                "entidad": datos["entidad"],
                "tasa": datos["tasa"],
                "dias": int(datos["dias"]),
                "comision": float(datos.get("comision") or 0.0),
                "monto": float(datos["monto"]),
                "fecha": datos.get("fecha"),
            }
            creado = api.post("/inversiones/renta-fija", payload)
            if isinstance(creado, dict) and local_id is not None and "id" in creado:
                self._ids_reales[("renta_fija", local_id)] = creado["id"]
            return {"creado": creado}

        if operacion == "editar_inversion_fija":
            iid = self._resolver_id("renta_fija", datos["id"])
            payload = {k: v for k, v in datos.items() if k != "id" and v is not None}
            return {"actualizado": api.put(f"/inversiones/renta-fija/{iid}", payload)}

        if operacion == "eliminar_inversion_fija":
            iid = self._resolver_id("renta_fija", datos["id"])
            api.delete(f"/inversiones/renta-fija/{iid}")
            return {}

        if operacion == "crear_inversion_variable":
            local_id = datos.get("id")
            payload = {
                "accion": datos["accion"],
                "broker": datos["broker"],
                "costo": float(datos["costo"]),
                "cantidad": int(datos["cantidad"]),
                "monto": float(datos["monto"]) if datos.get("monto") is not None else None,
                "comision": float(datos.get("comision") or 0.0),
                "costo_total": float(datos["costo_total"]) if datos.get("costo_total") is not None else None,
                "fecha": datos.get("fecha"),
            }
            creado = api.post("/inversiones/renta-variable", payload)
            if isinstance(creado, dict) and local_id is not None and "id" in creado:
                self._ids_reales[("renta_variable", local_id)] = creado["id"]
            return {"creado": creado}

        if operacion == "editar_inversion_variable":
            iid = self._resolver_id("renta_variable", datos["id"])
            payload = {k: v for k, v in datos.items() if k != "id" and v is not None}
            return {"actualizado": api.put(f"/inversiones/renta-variable/{iid}", payload)}

        if operacion == "eliminar_inversion_variable":
            iid = self._resolver_id("renta_variable", datos["id"])
            api.delete(f"/inversiones/renta-variable/{iid}")
            return {}

        if operacion == "crear_presupuesto":
            local_id = datos.get("id")
            cat = datos.get("categoria") or datos.get("nombre")
            payload = {
                "nombre": datos.get("nombre") or cat,
                "categoria": cat,
                "limite": float(datos["limite"]),
                "periodo": datos.get("periodo", "Mensual"),
                "mes_inicio": datos.get("mes_inicio", "Noviembre 2026"),
                "descripcion": datos.get("descripcion", ""),
            }
            creado = api.post("/presupuestos", payload)
            if isinstance(creado, dict) and local_id is not None and "id" in creado:
                self._ids_reales[("presupuestos", local_id)] = creado["id"]
            return {
                "creado": creado,
                "pres": api.get("/presupuestos"),
                "dash": api.get("/dashboard"),
            }

        if operacion == "editar_limites":
            limites = datos.get("limites") or {}
            pres_actual = api.get("/presupuestos") or {}
            por_cat = {
                p["categoria"].lower(): p["id"]
                for p in pres_actual.get("presupuestos", [])
                if "id" in p and "categoria" in p
            }
            for cat, nuevo_lim in limites.items():
                if nuevo_lim is not None and float(nuevo_lim) > 0:
                    pid = por_cat.get(cat.strip().lower())
                    if pid is not None:
                        api.put(f"/presupuestos/{pid}", {"limite": float(nuevo_lim)})
            return {
                "pres": api.get("/presupuestos"),
                "dash": api.get("/dashboard"),
            }

        if operacion == "eliminar_presupuesto":
            pid = datos.get("id")
            if pid is not None:
                pid = self._resolver_id("presupuestos", pid)
            else:
                cat = (datos.get("categoria") or "").strip().lower()
                pres_actual = api.get("/presupuestos") or {}
                for p in pres_actual.get("presupuestos", []):
                    if p.get("categoria", "").lower() == cat:
                        pid = p["id"]
                        break
            if pid is not None:
                api.delete(f"/presupuestos/{pid}")
            return {
                "pres": api.get("/presupuestos"),
                "dash": api.get("/dashboard"),
            }

        if operacion == "crear_categoria":
            resp = api.post("/categorias", {"nombre": datos["nombre"], "limite": 0.0})
            return {"categorias": (resp or {}).get("categorias")}

        if operacion == "eliminar_categoria":
            nombre = urllib.parse.quote(datos["nombre"], safe="")
            resp = api.delete(f"/categorias/{nombre}")
            return {"categorias": (resp or {}).get("categorias")}

        if operacion == "actualizar_perfil":
            payload = {}
            for campo in ("nombre", "primer_nombre", "apellido", "correo", "telefono"):
                if datos.get(campo) is not None:
                    payload[campo] = datos[campo]
            return {"usuario": api.put("/usuario/perfil", payload)}

        if operacion == "actualizar_preferencias":
            payload = {}
            if datos.get("moneda") is not None:
                payload["moneda"] = datos["moneda"]
            if datos.get("idioma") is not None:
                payload["idioma"] = datos["idioma"]
            if datos.get("tema") is not None:
                payload["tema"] = datos["tema"]
            return {"configuracion": api.put("/configuracion/preferencias", payload)}

        if operacion == "actualizar_notificaciones":
            return {"notificaciones": api.put("/configuracion/notificaciones", datos)}

        return None

    def _aplicar_respuesta(self, operacion, datos, res, est):
        if operacion == "crear_gasto" and isinstance(res.get("creado"), dict):
            local_id = datos.get("id")
            creado = res["creado"]
            est.gastos = [creado if g.get("id") == local_id else g for g in est.gastos]
        elif operacion == "editar_gasto" and isinstance(res.get("actualizado"), dict):
            act = res["actualizado"]
            est.gastos = [act if g.get("id") in (datos.get("id"), act.get("id")) else g for g in est.gastos]

        if operacion == "crear_ingreso" and isinstance(res.get("creado"), dict):
            local_id = datos.get("id")
            creado = res["creado"]
            est.ingresos = [creado if i.get("id") == local_id else i for i in est.ingresos]
        elif operacion == "editar_ingreso" and isinstance(res.get("actualizado"), dict):
            act = res["actualizado"]
            est.ingresos = [act if i.get("id") in (datos.get("id"), act.get("id")) else i for i in est.ingresos]

        if operacion == "crear_inversion_fija" and isinstance(res.get("creado"), dict):
            local_id = datos.get("id")
            creado = res["creado"]
            est.inversiones_renta_fija = [creado if i.get("id") == local_id else i for i in est.inversiones_renta_fija]
        elif operacion == "editar_inversion_fija" and isinstance(res.get("actualizado"), dict):
            act = res["actualizado"]
            est.inversiones_renta_fija = [
                act if i.get("id") in (datos.get("id"), act.get("id")) else i
                for i in est.inversiones_renta_fija
            ]
        elif operacion == "crear_inversion_variable" and isinstance(res.get("creado"), dict):
            local_id = datos.get("id")
            creado = res["creado"]
            est.inversiones_renta_variable = [creado if i.get("id") == local_id else i for i in est.inversiones_renta_variable]
        elif operacion == "editar_inversion_variable" and isinstance(res.get("actualizado"), dict):
            act = res["actualizado"]
            est.inversiones_renta_variable = [
                act if i.get("id") in (datos.get("id"), act.get("id")) else i
                for i in est.inversiones_renta_variable
            ]

        if operacion == "crear_presupuesto" and isinstance(res.get("creado"), dict):
            local_id = datos.get("id")
            creado = res["creado"]
            est.presupuestos = [creado if p.get("id") == local_id else p for p in est.presupuestos]

        if "dash" in res or "pres" in res:
            self._aplicar_resumen_dashboard(est, res.get("dash"), res.get("pres"))
        if "resumen" in res:
            self._aplicar_resumen_ingresos(est, res.get("resumen"))
        if isinstance(res.get("categorias"), list):
            est.categorias = list(res["categorias"])
        if isinstance(res.get("usuario"), dict):
            est.cargar_usuario(res["usuario"])
        if isinstance(res.get("configuracion"), dict):
            cfg = res["configuracion"]
            est.cargar_usuario(cfg)
            if cfg.get("tema") in ("claro", "oscuro"):
                est.nombre_tema = cfg["tema"]
        if isinstance(res.get("notificaciones"), dict):
            est.notificaciones = dict(res["notificaciones"])

    def _pedir_todo(self):
        return {
            "perfil": api.get("/usuario/perfil"),
            "dash": api.get("/dashboard"),
            "gastos": api.get("/gastos", params={"pagina": 1, "tamano": 100}),
            "ingresos": api.get("/ingresos", params={"pagina": 1, "tamano": 100}),
            "presupuestos": api.get("/presupuestos"),
            "inversiones": api.get(
                "/inversiones",
                params={"pagina_fija": 1, "tamano_fija": 100, "pagina_variable": 1, "tamano_variable": 100},
            ),
            "configuracion": api.get("/configuracion"),
        }

    def _aplicar_todo(self, resultado, est):
        self._ids_reales.clear()
        perfil = resultado.get("perfil")
        cfg = resultado.get("configuracion")
        if isinstance(perfil, dict):
            est.cargar_usuario(perfil)
        if isinstance(cfg, dict):
            est.cargar_usuario(cfg)
            if isinstance(cfg.get("notificaciones"), dict):
                est.notificaciones = dict(cfg["notificaciones"])
            if cfg.get("tema") in ("claro", "oscuro"):
                est.nombre_tema = cfg["tema"]

        gastos_resp = resultado.get("gastos")
        if isinstance(gastos_resp, dict):
            est.gastos = list(gastos_resp.get("items", []))

        ingresos_resp = resultado.get("ingresos")
        if isinstance(ingresos_resp, dict):
            est.ingresos = list(ingresos_resp.get("items", []))
            self._aplicar_resumen_ingresos(est, ingresos_resp.get("resumen"))

        inv_resp = resultado.get("inversiones")
        if isinstance(inv_resp, dict):
            est.inversiones_renta_fija = list(inv_resp.get("renta_fija", {}).get("items", []))
            est.inversiones_renta_variable = list(inv_resp.get("renta_variable", {}).get("items", []))

        self._aplicar_resumen_dashboard(est, resultado.get("dash"), resultado.get("presupuestos"))

        try:
            from tema import tema
            if est.nombre_tema in ("claro", "oscuro") and est.nombre_tema != tema.modo:
                tema.cambiar_tema(est.nombre_tema)
        except Exception:
            pass
        try:
            import i18n
            u = est.usuario_actual
            i18n.aplicar_ajustes(u.get("idioma"), u.get("moneda"))
        except Exception:
            pass

    def cargar_todo_sincrono(self, estado):
        """Carga sincrónicamente toda la información desde el backend en `estado`."""
        self.estado = estado
        estado.cargando = True
        try:
            resultado = self._pedir_todo()
            self._aplicar_todo(resultado, estado)
        finally:
            estado.cargando = False

    def cargar_todo(self, estado):
        """Pide al backend todas las colecciones y métricas de forma asíncrona."""
        self.estado = estado
        estado.cargando = True

        def listo(resultado):
            self._aplicar_todo(resultado, estado)
            estado.cargando = False

        def fallo(e):
            estado.cargando = False
            if isinstance(e, ErrorServicio) and e.estado == 401:
                try:
                    import sesion
                    sesion.limpiar()
                except Exception:
                    pass
                api.token = None
            self._error(e)

        ejecutar_async(self._pedir_todo, listo, fallo)

    def _error(self, e):
        if self.al_error:
            self.al_error(e.mensaje if isinstance(e, ErrorServicio) else str(e))


def activar_datos(estado, token):
    """Tras iniciar sesión (o restaurarla): si hay API, conecta `estado` con el backend y carga los datos."""
    if not usa_api():
        return
    from componentes.avisos import mostrar_aviso
    api.token = token
    estado.sincronizador = SincronizadorAPI(estado=estado, al_error=lambda m: mostrar_aviso(m, "error"))
    estado.sincronizador.cargar_todo(estado)
