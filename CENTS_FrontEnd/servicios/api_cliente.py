"""CENTS - Cliente HTTP ligero (JSON + token Bearer) para hablar con el backend Flask."""
import json
import urllib.error
import urllib.parse
import urllib.request

from servicios.config import obtener_api_url, obtener_timeout


class ErrorServicio(Exception):
    """Error al hablar con el back. `mensaje` conserva el detalle del servidor cuando existe."""
    def __init__(self, mensaje, estado=None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.estado = estado


class ApiCliente:
    def __init__(self):
        self.token = None

    def solicitar(self, metodo, ruta, datos=None, params=None):
        base = obtener_api_url()
        if not base:
            raise ErrorServicio("CENTS_API_URL no está configurada.")

        url = f"{base}{ruta}"
        if params:
            limpios = {k: v for k, v in params.items() if v is not None and v != ""}
            if limpios:
                url = f"{url}?{urllib.parse.urlencode(limpios)}"

        cuerpo = json.dumps(datos).encode("utf-8") if datos is not None else None
        cabeceras = {"Accept": "application/json"}
        if datos is not None:
            cabeceras["Content-Type"] = "application/json"
        if self.token:
            cabeceras["Authorization"] = f"Bearer {self.token}"

        peticion = urllib.request.Request(
            url,
            data=cuerpo,
            method=metodo.upper(),
            headers=cabeceras,
        )
        host = urllib.parse.urlparse(url).hostname or ""
        try:
            if host in ("127.0.0.1", "localhost", "::1"):
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                ctx_resp = opener.open(peticion, timeout=obtener_timeout())
            else:
                ctx_resp = urllib.request.urlopen(peticion, timeout=obtener_timeout())

            with ctx_resp as r:
                if r.status == 204:
                    return None
                texto = r.read().decode("utf-8")
                return json.loads(texto) if texto else None
        except urllib.error.HTTPError as e:
            mensaje = "Correo o contraseña incorrectos." if e.code in (401, 403) else f"Error HTTP {e.code}"
            try:
                cuerpo_err = e.read().decode("utf-8")
                if cuerpo_err:
                    data_err = json.loads(cuerpo_err)
                    if isinstance(data_err, dict) and data_err.get("detail"):
                        mensaje = str(data_err["detail"])
            except Exception:
                pass
            raise ErrorServicio(mensaje, e.code) from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ErrorServicio(f"No se pudo conectar con el servidor: {e}", 0) from e

    def get(self, ruta, params=None):
        return self.solicitar("GET", ruta, params=params)

    def post(self, ruta, datos=None):
        return self.solicitar("POST", ruta, datos=datos)

    def put(self, ruta, datos=None):
        return self.solicitar("PUT", ruta, datos=datos)

    def delete(self, ruta):
        return self.solicitar("DELETE", ruta)


api = ApiCliente()
