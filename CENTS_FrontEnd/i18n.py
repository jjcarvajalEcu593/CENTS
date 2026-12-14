"""
CENTS - Idiomas y monedas

Los textos del código están en español y los importes en dólares (moneda base). Este módulo:
- traduce cualquier texto al idioma elegido (traducir) usando traducciones.py,
- convierte los importes "$ 1,245.80" a la moneda elegida (EUR, MXN...) al mostrarlos,
- instala un enlace en Label y TextInput para que TODA la interfaz se traduzca y convierta sola,
  y se actualice al instante cuando el usuario guarda otro idioma o moneda.

La parte de texto/monedas no depende de Kivy (se puede probar sola); Kivy solo se usa en instalar().
Las tasas de cambio son fijas de ejemplo: cuando haya back, deben venir de él.
"""
import re
from traducciones import TRAD, REGLAS, SUFIJOS

# código: (símbolo, tasa respecto al dólar, (nombre es, en, pt))
MONEDAS = {
    "USD": ("$", 1.0, ("Dólar estadounidense", "US dollar", "Dólar americano")),
    "EUR": ("€", 0.92, ("Euro", "Euro", "Euro")),
    "MXN": ("MX$", 17.40, ("Peso mexicano", "Mexican peso", "Peso mexicano")),
}
IDIOMAS = {"Español (ES)": "es", "English (EN)": "en", "Português (PT)": "pt"}

_cfg = {"idioma": "es", "moneda": "USD"}
_IDX = {"en": 0, "pt": 1}
_TAG = re.compile(r"(\[/?[a-zA-Z]+(?:=[^\]]*)?\])")
_MONTO = re.compile(r"(?<![A-Za-z])\$(\s?)(\d[\d,]*)(\.\d+)?")


# ------------------------------------------------------------------ configuración
def configurar(idioma_txt=None, moneda_txt=None):
    """Acepta los textos de las píldoras ("English (EN)", "EUR (€)") o los códigos ("en", "EUR")."""
    if idioma_txt:
        _cfg["idioma"] = IDIOMAS.get(idioma_txt, idioma_txt if idioma_txt in ("es", "en", "pt") else _cfg["idioma"])
    if moneda_txt:
        codigo = str(moneda_txt).split(" ")[0].upper()
        if codigo in MONEDAS:
            _cfg["moneda"] = codigo


def idioma():
    return _cfg["idioma"]


def moneda():
    return _cfg["moneda"]


def simbolo():
    return MONEDAS[_cfg["moneda"]][0]


def tasa():
    return MONEDAS[_cfg["moneda"]][1]


def a_moneda(usd):
    """Importe en dólares (base) -> moneda elegida."""
    return usd * tasa()


def a_base(valor):
    """Importe escrito en la moneda elegida -> dólares (base), que es como se guarda."""
    return valor / tasa()


def nombre_moneda():
    idx = {"es": 0, "en": 1, "pt": 2}[_cfg["idioma"]]
    return MONEDAS[_cfg["moneda"]][2][idx]


def dinero(usd, decimales=2):
    """Texto de un importe ya convertido: '€ 1,145.14' (para PDFs y textos armados a mano)."""
    return f"{simbolo()} {a_moneda(usd):,.{decimales}f}"


# --------------------------------------------------------------------- traducción
def _core(texto, i):
    """Traduce un texto sin etiquetas de formato. i: 0 inglés, 1 portugués."""
    if texto in TRAD:
        return TRAD[texto][i]
    for sufijo, trad in SUFIJOS.items():
        if sufijo in texto:
            texto = texto.replace(sufijo, trad[i])
    for patron, en, pt, traducir_grupos in REGLAS:
        m = re.match(patron, texto)
        if m:
            vals = ["" if g is None else g for g in m.groups()]
            for k in traducir_grupos:
                vals[k] = _core(vals[k], i)
            return (en, pt)[i].format(*vals)
    if "\n" in texto:
        return "\n".join(_core(l, i) if l.strip() else l for l in texto.split("\n"))
    return texto


def _segmento(s):
    nucleo = s.strip()
    izq = s[: len(s) - len(s.lstrip())]
    der = s[len(s.rstrip()):]
    if _cfg["idioma"] != "es":
        nucleo = _core(nucleo, _IDX[_cfg["idioma"]])
    return izq + nucleo.replace("($)", f"({simbolo()})") + der


def _convertir_montos(texto):
    if _cfg["moneda"] == "USD":
        return texto

    def sub(m):
        espacio, entero, dec = m.group(1), m.group(2), m.group(3) or ""
        valor = float(entero.replace(",", "") + dec)
        return f"{simbolo()}{espacio}{a_moneda(valor):,.{max(len(dec) - 1, 0)}f}"
    return _MONTO.sub(sub, texto)


def traducir(texto):
    """Traduce y convierte importes de un texto (respeta las etiquetas [b], [color=...], [font=...])."""
    if not isinstance(texto, str) or not texto:
        return texto
    partes = []
    for p in _TAG.split(texto):
        partes.append(p if (not p or _TAG.fullmatch(p) or not p.strip()) else _segmento(p))
    return _convertir_montos("".join(partes))


# ------------------------------------------------------------- enlace con Kivy
_instalado = False
_widgets = None


def _aplicar(w):
    nuevo = traducir(w._i18n_orig)
    if nuevo != getattr(w, w._i18n_prop):
        w._i18n_ocupado = True
        setattr(w, w._i18n_prop, nuevo)
        w._i18n_ocupado = False
    w._i18n_ult = nuevo


def _al_cambiar(w, valor):
    if w._i18n_ocupado or valor == w._i18n_ult:
        return
    w._i18n_orig = valor  # texto nuevo escrito por la app (siempre en español / dólares)
    _aplicar(w)


def _registrar(w, prop):
    w._i18n_prop = prop
    w._i18n_orig = getattr(w, prop)
    w._i18n_ult = None
    w._i18n_ocupado = False
    w.bind(**{prop: _al_cambiar})
    _widgets.add(w)
    _aplicar(w)


def retraducir_todo():
    """Vuelve a traducir/convertir todos los textos ya creados (tras cambiar idioma o moneda)."""
    for w in list(_widgets):
        _aplicar(w)


def aplicar_ajustes(idioma_txt, moneda_txt):
    configurar(idioma_txt, moneda_txt)
    if _instalado:
        retraducir_todo()


def instalar():
    """Hace que todo Label/Button y TextInput(hint_text) pase por traducir() al crearse o cambiar."""
    global _instalado, _widgets
    if _instalado:
        return
    from weakref import WeakSet
    from kivy.uix.label import Label
    from kivy.uix.textinput import TextInput
    _widgets = WeakSet()
    _instalado = True

    orig_label = Label.__init__
    orig_texto = TextInput.__init__

    def label_init(self, *args, **kwargs):
        orig_label(self, *args, **kwargs)
        _registrar(self, "text")

    def texto_init(self, *args, **kwargs):
        orig_texto(self, *args, **kwargs)
        _registrar(self, "hint_text")

    Label.__init__ = label_init
    TextInput.__init__ = texto_init
