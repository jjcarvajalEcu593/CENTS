"""
CENTS - Catálogos y entidades de dominio.

Define los catálogos base y estructuras compartidas del sistema financiero CENTS.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


CATEGORIAS_GASTO_DEFECTO: List[str] = [
    "Alimentación",
    "Transporte",
    "Vivienda",
    "Salud",
    "Ocio",
    "Servicios",
    "Entretenimiento",
]

CATEGORIAS_INGRESO_DEFECTO: List[str] = [
    "Salario",
    "Freelance",
    "Intereses",
    "Bonos",
]

METODOS_GASTO_DEFECTO: List[str] = ["Efectivo", "Tarjeta", "Transferencia"]
METODOS_INGRESO_DEFECTO: List[str] = ["Efectivo", "Transferencia", "Depósito"]

MONEDAS_SOPORTADAS: List[str] = ["USD ($)", "EUR (€)", "MXN (Peso)"]
IDIOMAS_SOPORTADOS: List[str] = ["Español (ES)", "English (EN)", "Português (PT)"]
TEMAS_SOPORTADOS: List[str] = ["claro", "oscuro", "sistema"]


@dataclass
class DatosUsuario:
    id: str
    nombre: str
    primer_nombre: str
    apellido: str
    correo: str
    contrasena_hash: str
    telefono: str = "+593 99 000 0000"
    tipo_cuenta: str = "Personal"
    fecha_registro: str = "15 de octubre de 2026"
    moneda: str = "USD ($)"
    idioma: str = "Español (ES)"
    tema: str = "claro"
    iniciales: str = "SG"
    foto_nombre: Optional[str] = None
    ultima_actualizacion_clave: str = "hace 30 días"


@dataclass
class EspacioFinanciero:
    """Agrupa las colecciones y preferencias de un usuario en memoria."""
    usuario: DatosUsuario
    notificaciones: Dict[str, bool] = field(default_factory=lambda: {
        "general": True,
        "presupuesto": True,
        "pagos": True,
        "resumen": False,
        "consejos": True,
        "novedades": False,
    })
    seguridad: Dict[str, bool] = field(default_factory=lambda: {
        "dos_pasos": False,
        "alertas_acceso": True,
    })
    categorias: List[str] = field(default_factory=lambda: list(CATEGORIAS_GASTO_DEFECTO))
    gastos: List[Dict] = field(default_factory=list)
    ingresos: List[Dict] = field(default_factory=list)
    presupuestos: List[Dict] = field(default_factory=list)
    inversiones_renta_fija: List[Dict] = field(default_factory=list)
    inversiones_renta_variable: List[Dict] = field(default_factory=list)
    presupuesto_total: float = 0.0
    total_gastado: float = 0.0
    total_ingresado: float = 0.0
    gasto_promedio_diario: float = 41.53
    ingreso_promedio_diario: float = 46.53
    ingreso_mes_actual: float = 1415.00
    secuencias: Dict[str, int] = field(default_factory=lambda: {
        "gasto": 1,
        "ingreso": 1,
        "presupuesto": 1,
        "renta_fija": 1,
        "renta_variable": 1,
    })
