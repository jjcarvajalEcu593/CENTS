"""
CENTS - Utilidades de fechas, números, paginación y exportación CSV.

Compatible con los formatos de fecha del frontend ("01 Nov 2026", "01/11/2026",
"1-11-2026" y "2026-11-01").
"""

import csv
import io
import math
import re
from datetime import date, datetime
from typing import Any, Iterable, List, Optional, Sequence, Tuple

MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]
MESES_ABREV = [
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
]

_MES_A_NUM = {}
for _i, _nombre in enumerate(MESES, start=1):
    _MES_A_NUM[_nombre.lower()] = _i
    _MES_A_NUM[_nombre[:3].lower()] = _i
_MES_A_NUM["sept"] = 9
_MES_A_NUM["set"] = 9
for _i, _ing in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"],
    start=1,
):
    _MES_A_NUM.setdefault(_ing, _i)


def parsear_fecha(texto: Any) -> Optional[date]:
    """Convierte '01 Nov 2026', '01/11/2026', '1-11-2026' o '2026-11-01' en date."""
    if isinstance(texto, date):
        return texto
    if not texto:
        return None
    t = str(texto).strip()
    try:
        m = re.match(r"^(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóúñÑ]+)\.?\s+(\d{4})$", t)
        if m:
            mes = _MES_A_NUM.get(m.group(2).lower())
            return date(int(m.group(3)), mes, int(m.group(1))) if mes else None

        m = re.match(r"^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})$", t)
        if m:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))

        m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", t)
        if m:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    return None


def formatear_fecha(d: date) -> str:
    """date -> '01 Nov 2026'."""
    return f"{d.day:02d} {MESES_ABREV[d.month - 1]} {d.year}"


def normalizar_fecha(texto: Any) -> str:
    """Valida y normaliza una fecha al formato estándar '01 Nov 2026'."""
    d = parsear_fecha(texto)
    if d is None:
        raise ValueError("Fecha inválida. Usa formatos como 'dd/mm/aaaa', 'aaaa-mm-dd' o '01 Nov 2026'.")
    return formatear_fecha(d)


def fecha_orden(texto: Any) -> date:
    """Clave para ordenar fechas de más reciente a más antigua."""
    return parsear_fecha(texto) or date.min


def mes_de(texto: Any) -> Optional[Tuple[int, int]]:
    """'01 Nov 2026' -> (2026, 11); None si la fecha no es válida."""
    d = parsear_fecha(texto)
    return (d.year, d.month) if d else None


def parsear_filtro_mes(mes: Optional[str]) -> Optional[Tuple[int, int]]:
    """Acepta '2026-11' o '11/2026' y devuelve (2026, 11)."""
    if not mes:
        return None
    t = mes.strip()
    m = re.match(r"^(\d{4})-(\d{1,2})$", t)
    if m:
        anio, num_mes = int(m.group(1)), int(m.group(2))
        if 1 <= num_mes <= 12:
            return (anio, num_mes)
    m = re.match(r"^(\d{1,2})[/\-](\d{4})$", t)
    if m:
        num_mes, anio = int(m.group(1)), int(m.group(2))
        if 1 <= num_mes <= 12:
            return (anio, num_mes)
    raise ValueError("El parámetro 'mes' debe tener el formato 'AAAA-MM' (ej. '2026-11').")


def mes_actual() -> Tuple[int, int]:
    hoy = date.today()
    return (hoy.year, hoy.month)


def en_mes_actual(texto: Any) -> bool:
    return mes_de(texto) == mes_actual()


def nombre_mes(clave: Tuple[int, int]) -> str:
    return f"{MESES[clave[1] - 1]} {clave[0]}"


def a_numero(valor: Any) -> float:
    """Convierte '$1,250.50' / '12,5' / 15 a float."""
    if isinstance(valor, (int, float)):
        return float(valor)
    s = str(valor).replace("$", "").replace("%", "").replace(" ", "").strip()
    if not s:
        raise ValueError("Valor numérico vacío")
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    return float(s)


def paginar(items: Sequence[Any], pagina: int, tamano: int) -> dict:
    """Aplica paginación segura sobre una secuencia y devuelve metadatos."""
    total = len(items)
    total_paginas = max(1, math.ceil(total / tamano)) if tamano > 0 else 1
    pagina_segura = max(1, min(pagina, total_paginas))
    inicio = (pagina_segura - 1) * tamano
    visibles = list(items[inicio : inicio + tamano])
    return {
        "items": visibles,
        "total": total,
        "pagina": pagina_segura,
        "tamano": tamano,
        "total_paginas": total_paginas,
    }


def generar_csv(cabeceras: Sequence[str], filas: Iterable[Sequence[Any]]) -> str:
    """Genera un contenido CSV con BOM UTF-8 compatible con Excel."""
    buffer = io.StringIO()
    buffer.write("\ufeff")
    escritor = csv.writer(buffer)
    escritor.writerow(cabeceras)
    for fila in filas:
        escritor.writerow(fila)
    return buffer.getvalue()


def calcular_iniciales(primer_nombre: str, apellido: str = "") -> str:
    p = primer_nombre.strip()
    a = apellido.strip()
    iniciales = (p[0] if p else "") + (a[0] if a else "")
    return iniciales.upper() if iniciales else "U"


def _texto_pdf(valor: Any) -> str:
    s = str(valor if valor is not None else "")
    s = (
        s.replace("\r", " ")
        .replace("\n", " ")
        .replace("–", "-")
        .replace("—", "-")
        .replace("«", '"')
        .replace("»", '"')
        .replace("·", "-")
    )
    datos = s.encode("cp1252", errors="replace")
    salida = []
    for b in datos:
        if b in (40, 41, 92):
            salida.append("\\" + chr(b))
        elif 32 <= b <= 126:
            salida.append(chr(b))
        else:
            salida.append(f"\\{b:03o}")
    return "".join(salida)


def _truncar_texto(texto: Any, max_chars: int) -> str:
    s = str(texto if texto is not None else "").strip()
    if len(s) <= max_chars:
        return s
    return s[: max(1, max_chars - 3)] + "..."


def _ensamblar_pdf(paginas_cmds: Sequence[Sequence[str]], ancho: float, alto: float) -> bytes:
    objetos: List[bytes] = []
    objetos.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    num_pags = len(paginas_cmds)
    hijos = " ".join(f"{5 + i * 2} 0 R" for i in range(num_pags))
    objetos.append(f"<< /Type /Pages /Kids [{hijos}] /Count {num_pags} >>".encode("ascii"))
    objetos.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objetos.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")

    for i, cmds in enumerate(paginas_cmds):
        obj_page = 5 + i * 2
        obj_content = obj_page + 1
        stream_bytes = "\n".join(cmds).encode("latin1", errors="replace")
        pagina_dict = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {ancho:.0f} {alto:.0f}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {obj_content} 0 R >>"
        ).encode("ascii")
        contenido = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        objetos.append(pagina_dict)
        objetos.append(contenido)

    salida = io.BytesIO()
    salida.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for idx, cuerpo in enumerate(objetos, start=1):
        offsets.append(salida.tell())
        salida.write(f"{idx} 0 obj\n".encode("ascii"))
        salida.write(cuerpo)
        salida.write(b"\nendobj\n")

    xref_pos = salida.tell()
    salida.write(f"xref\n0 {len(objetos) + 1}\n".encode("ascii"))
    salida.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        salida.write(f"{off:010d} 00000 n \n".encode("ascii"))
    salida.write(
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return salida.getvalue()


def generar_pdf_secciones(
    titulo: str,
    subtitulo: str,
    secciones: Sequence[dict],
    resumen: Optional[Sequence[Tuple[str, str]]] = None,
    usuario: str = "",
) -> bytes:
    """Genera un PDF A4 horizontal con encabezado CENTS, tarjetas resumen y tablas paginadas."""
    ancho_pagina = 842.0
    alto_pagina = 595.0
    margen_x = 36.0
    margen_sup = 36.0
    margen_inf = 40.0
    ancho_util = ancho_pagina - 2 * margen_x

    paginas_cmds: List[List[str]] = []
    cmds: List[str] = []
    y = alto_pagina - margen_sup

    def iniciar_pagina(primera: bool) -> None:
        nonlocal cmds, y
        cmds = []
        y = alto_pagina - margen_sup
        if primera:
            cmds.append("0.145 0.388 0.922 rg")
            cmds.append(f"{margen_x:.1f} {y - 52:.1f} {ancho_util:.1f} 52 re f")
            cmds.append("1 1 1 rg")
            cmds.append(f"BT /F2 16 Tf {margen_x + 16:.1f} {y - 23:.1f} Td ({_texto_pdf(titulo)}) Tj ET")
            cmds.append(f"BT /F1 9.5 Tf {margen_x + 16:.1f} {y - 40:.1f} Td ({_texto_pdf(subtitulo)}) Tj ET")
            fecha_gen = datetime.now().strftime("%d/%m/%Y %H:%M")
            meta = f"Generado: {fecha_gen}" + (f"  |  {usuario}" if usuario else "")
            cmds.append(f"BT /F1 8.5 Tf {ancho_pagina - margen_x - 210:.1f} {y - 22:.1f} Td ({_texto_pdf(meta)}) Tj ET")
            y -= 68

            if resumen:
                caja_w = (ancho_util - (len(resumen) - 1) * 10) / max(1, len(resumen))
                for idx, (etq, val) in enumerate(resumen):
                    cx = margen_x + idx * (caja_w + 10)
                    cmds.append("0.945 0.961 0.976 rg")
                    cmds.append(f"{cx:.1f} {y - 38:.1f} {caja_w:.1f} 38 re f")
                    cmds.append("0.886 0.909 0.941 RG 0.8 w")
                    cmds.append(f"{cx:.1f} {y - 38:.1f} {caja_w:.1f} 38 re S")
                    cmds.append("0.392 0.455 0.545 rg")
                    cmds.append(f"BT /F1 8 Tf {cx + 10:.1f} {y - 14:.1f} Td ({_texto_pdf(etq)}) Tj ET")
                    cmds.append("0.059 0.090 0.165 rg")
                    cmds.append(f"BT /F2 11 Tf {cx + 10:.1f} {y - 29:.1f} Td ({_texto_pdf(val)}) Tj ET")
                y -= 52
        else:
            cmds.append("0.392 0.455 0.545 rg")
            cmds.append(f"BT /F2 10 Tf {margen_x:.1f} {y - 14:.1f} Td ({_texto_pdf(titulo)} - Continuacion) Tj ET")
            y -= 28

    def asegurar_espacio(altura: float) -> bool:
        nonlocal y
        if y - altura < margen_inf:
            paginas_cmds.append(cmds)
            iniciar_pagina(primera=False)
            return True
        return False

    def dibujar_cabecera_tabla(columnas: Sequence[Tuple[str, float, str, int]]) -> None:
        nonlocal y
        cmds.append("0.937 0.965 1.0 rg")
        cmds.append(f"{margen_x:.1f} {y - 20:.1f} {ancho_util:.1f} 20 re f")
        cmds.append("0.145 0.388 0.922 rg")
        x_col = margen_x + 8
        for nombre, ancho_col, alineacion, max_c in columnas:
            txt = _truncar_texto(nombre, max_c)
            if alineacion == "right":
                px = x_col + ancho_col - 14 - min(len(txt) * 4.5, ancho_col - 10)
            else:
                px = x_col
            cmds.append(f"BT /F2 8 Tf {px:.1f} {y - 13:.1f} Td ({_texto_pdf(txt)}) Tj ET")
            x_col += ancho_col
        y -= 22

    iniciar_pagina(primera=True)
    for seccion in secciones:
        titulo_sec = seccion.get("titulo", "")
        columnas = seccion["columnas"]
        filas = seccion["filas"]

        asegurar_espacio(58)
        if titulo_sec:
            cmds.append("0.059 0.090 0.165 rg")
            cmds.append(f"BT /F2 11 Tf {margen_x:.1f} {y - 14:.1f} Td ({_texto_pdf(titulo_sec)}) Tj ET")
            y -= 22
        dibujar_cabecera_tabla(columnas)

        if not filas:
            cmds.append("0.58 0.639 0.722 rg")
            cmds.append(f"BT /F1 9 Tf {margen_x + 8:.1f} {y - 14:.1f} Td (Sin registros para los filtros seleccionados.) Tj ET")
            y -= 24
            continue

        for idx_fila, fila in enumerate(filas):
            if asegurar_espacio(20):
                dibujar_cabecera_tabla(columnas)
            if idx_fila % 2 == 1:
                cmds.append("0.978 0.984 0.992 rg")
                cmds.append(f"{margen_x:.1f} {y - 18:.1f} {ancho_util:.1f} 18 re f")
            cmds.append("0.91 0.93 0.96 RG 0.5 w")
            cmds.append(f"{margen_x:.1f} {y - 18:.1f} m {margen_x + ancho_util:.1f} {y - 18:.1f} l S")
            cmds.append("0.059 0.090 0.165 rg")
            x_col = margen_x + 8
            for val, (_, ancho_col, alineacion, max_c) in zip(fila, columnas):
                txt = _truncar_texto(val, max_c)
                if alineacion == "right":
                    px = x_col + ancho_col - 14 - min(len(txt) * 4.4, ancho_col - 10)
                else:
                    px = x_col
                cmds.append(f"BT /F1 8.5 Tf {px:.1f} {y - 12.5:.1f} Td ({_texto_pdf(txt)}) Tj ET")
                x_col += ancho_col
            y -= 18
        y -= 14

    paginas_cmds.append(cmds)
    total_paginas = len(paginas_cmds)
    for num, p_cmds in enumerate(paginas_cmds, start=1):
        p_cmds.append("0.58 0.639 0.722 rg")
        pie = f"CENTS - Finanzas Bajo Control   |   Pagina {num} de {total_paginas}"
        p_cmds.append(f"BT /F1 8 Tf {margen_x:.1f} 20 Td ({_texto_pdf(pie)}) Tj ET")

    return _ensamblar_pdf(paginas_cmds, ancho_pagina, alto_pagina)
