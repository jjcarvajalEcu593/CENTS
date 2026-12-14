"""
CENTS - Conexión y esquema local con SQLite (sin servidor de BD externo).

Gestiona la creación automática de tablas en `cents.db` y la carga inicial
de datos semilla cuando la base de datos se crea por primera vez.
"""

import json
import os
import sqlite3
from contextlib import contextmanager
from typing import Iterator, Optional

from app.core.config import config, resolver_ruta_bd
from app.core.seguridad import hashear_contrasena
from app.models.entidades import CATEGORIAS_GASTO_DEFECTO


_ESQUEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
    id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    primer_nombre TEXT NOT NULL,
    apellido TEXT NOT NULL DEFAULT '',
    correo TEXT NOT NULL UNIQUE COLLATE NOCASE,
    contrasena_hash TEXT NOT NULL,
    telefono TEXT NOT NULL DEFAULT '+593 99 000 0000',
    tipo_cuenta TEXT NOT NULL DEFAULT 'Personal',
    fecha_registro TEXT NOT NULL,
    moneda TEXT NOT NULL DEFAULT 'USD ($)',
    idioma TEXT NOT NULL DEFAULT 'Español (ES)',
    tema TEXT NOT NULL DEFAULT 'claro',
    iniciales TEXT NOT NULL DEFAULT 'U',
    foto_nombre TEXT,
    ultima_actualizacion_clave TEXT NOT NULL DEFAULT 'hace 30 días',
    presupuesto_total REAL NOT NULL DEFAULT 0.0,
    total_gastado REAL NOT NULL DEFAULT 0.0,
    total_ingresado REAL NOT NULL DEFAULT 0.0,
    gasto_promedio_diario REAL NOT NULL DEFAULT 0.0,
    ingreso_promedio_diario REAL NOT NULL DEFAULT 0.0,
    ingreso_mes_actual REAL NOT NULL DEFAULT 0.0
);

CREATE TABLE IF NOT EXISTS configuraciones_notificacion (
    usuario_id TEXT PRIMARY KEY REFERENCES usuarios(id) ON DELETE CASCADE,
    general INTEGER NOT NULL DEFAULT 1,
    presupuesto INTEGER NOT NULL DEFAULT 1,
    pagos INTEGER NOT NULL DEFAULT 1,
    resumen INTEGER NOT NULL DEFAULT 0,
    consejos INTEGER NOT NULL DEFAULT 1,
    novedades INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS configuraciones_seguridad (
    usuario_id TEXT PRIMARY KEY REFERENCES usuarios(id) ON DELETE CASCADE,
    dos_pasos INTEGER NOT NULL DEFAULT 0,
    alertas_acceso INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS categorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id TEXT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    UNIQUE(usuario_id, nombre)
);

CREATE TABLE IF NOT EXISTS gastos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id TEXT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    categoria TEXT NOT NULL,
    metodo TEXT NOT NULL,
    monto REAL NOT NULL,
    notas TEXT NOT NULL DEFAULT '',
    comprobante TEXT
);

CREATE TABLE IF NOT EXISTS ingresos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id TEXT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    categoria TEXT NOT NULL,
    metodo TEXT NOT NULL,
    monto REAL NOT NULL,
    notas TEXT NOT NULL DEFAULT '',
    comprobante TEXT
);

CREATE TABLE IF NOT EXISTS presupuestos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id TEXT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    categoria TEXT NOT NULL,
    nombre TEXT NOT NULL DEFAULT '',
    periodo TEXT NOT NULL DEFAULT 'Mensual',
    mes_inicio TEXT NOT NULL DEFAULT 'Noviembre 2026',
    descripcion TEXT NOT NULL DEFAULT '',
    gastado REAL NOT NULL DEFAULT 0.0,
    limite REAL NOT NULL,
    porcentaje INTEGER NOT NULL DEFAULT 0,
    estado TEXT NOT NULL DEFAULT 'Dentro del presupuesto',
    color_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS inversiones_renta_fija (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id TEXT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    entidad TEXT NOT NULL,
    tasa TEXT NOT NULL,
    dias TEXT NOT NULL,
    comision REAL NOT NULL DEFAULT 0.0,
    monto REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS inversiones_renta_variable (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id TEXT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    accion TEXT NOT NULL,
    broker TEXT NOT NULL,
    costo REAL NOT NULL,
    cantidad INTEGER NOT NULL,
    monto REAL NOT NULL,
    comision REAL NOT NULL DEFAULT 0.0,
    costo_total REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS tokens_revocados (
    token TEXT PRIMARY KEY,
    revocado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


_ruta_bd_activa: str = config.ruta_bd
_ruta_bd_personalizada: bool = False


def establecer_ruta_bd(ruta_bd: str) -> None:
    """Permite configurar la ruta de SQLite (útil para pruebas aisladas)."""
    global _ruta_bd_activa, _ruta_bd_personalizada
    _ruta_bd_activa = ruta_bd
    _ruta_bd_personalizada = True


def obtener_ruta_bd() -> str:
    return _ruta_bd_activa


def crear_conexion(ruta_bd: Optional[str] = None) -> sqlite3.Connection:
    """Abre una conexión SQLite configurada con Row factory y llaves foráneas."""
    destino = ruta_bd or _ruta_bd_activa
    if destino != ":memory:" and not destino.startswith("file:"):
        directorio_padre = os.path.dirname(os.path.abspath(destino))
        if directorio_padre:
            os.makedirs(directorio_padre, exist_ok=True)
    conn = sqlite3.connect(destino, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def obtener_bd(ruta_bd: Optional[str] = None) -> Iterator[sqlite3.Connection]:
    """Context manager transaccional para ejecutar consultas SQLite de forma segura."""
    conn = crear_conexion(ruta_bd)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _sembrar_usuario_demo(conn: sqlite3.Connection) -> None:
    """Inserta los datos iniciales de demostración si la tabla de usuarios está vacía."""
    existe = conn.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone()
    if existe is not None:
        return

    uid = "FIN 2026 00128"
    conn.execute(
        """
        INSERT INTO usuarios (
            id, nombre, primer_nombre, apellido, correo, contrasena_hash,
            telefono, tipo_cuenta, fecha_registro, moneda, idioma, tema,
            iniciales, presupuesto_total, total_gastado, total_ingresado,
            gasto_promedio_diario, ingreso_promedio_diario, ingreso_mes_actual
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            uid, "Steven Guarnizo", "Steven", "Guarnizo", "usuario@gmail.com",
            hashear_contrasena("Cents2026"), "+593 99 000 0000", "Personal",
            "15 de octubre de 2026", "USD ($)", "Español (ES)", "claro", "SG",
            2000.00, 1245.80, 1245.80, 41.53, 46.53, 1415.00,
        ),
    )

    conn.execute(
        "INSERT INTO configuraciones_notificacion (usuario_id) VALUES (?)",
        (uid,),
    )
    conn.execute(
        "INSERT INTO configuraciones_seguridad (usuario_id) VALUES (?)",
        (uid,),
    )

    for cat in CATEGORIAS_GASTO_DEFECTO:
        conn.execute(
            "INSERT INTO categorias (usuario_id, nombre) VALUES (?, ?)",
            (uid, cat),
        )

    gastos = [
        ("01 Nov 2026", "Supermercado semanal", "Alimentación", "Tarjeta", 86.50),
        ("31 Oct 2026", "Taxi al trabajo", "Transporte", "Efectivo", 12.00),
        ("30 Oct 2026", "Internet hogar", "Servicios", "Transferencia", 35.00),
        ("29 Oct 2026", "Cena con amigos", "Entretenimiento", "Tarjeta", 28.50),
        ("28 Oct 2026", "Compra farmacia", "Salud", "Efectivo", 16.80),
        ("27 Oct 2026", "Pago de arriendo", "Vivienda", "Transferencia", 350.00),
        ("26 Oct 2026", "Combustible", "Transporte", "Tarjeta", 40.00),
        ("25 Oct 2026", "Café y desayuno", "Alimentación", "Efectivo", 8.75),
        ("24 Oct 2026", "Suscripción música", "Entretenimiento", "Tarjeta", 5.99),
        ("23 Oct 2026", "Productos de limpieza", "Vivienda", "Tarjeta", 22.40),
        ("22 Oct 2026", "Pago de luz", "Servicios", "Transferencia", 28.40),
        ("20 Oct 2026", "Mercado de frutas", "Alimentación", "Efectivo", 18.60),
        ("18 Oct 2026", "Cine y palomitas", "Entretenimiento", "Tarjeta", 14.50),
        ("15 Oct 2026", "Pasaje de bus", "Transporte", "Efectivo", 6.00),
        ("12 Oct 2026", "Consulta médica", "Salud", "Tarjeta", 45.00),
        ("08 Oct 2026", "Plan de celular", "Servicios", "Transferencia", 22.00),
        ("28 Sep 2026", "Pago de arriendo", "Vivienda", "Transferencia", 350.00),
        ("22 Sep 2026", "Supermercado quincenal", "Alimentación", "Tarjeta", 74.30),
        ("17 Sep 2026", "Gasolina", "Transporte", "Tarjeta", 38.00),
        ("10 Sep 2026", "Salida a restaurante", "Ocio", "Tarjeta", 32.50),
        ("05 Sep 2026", "Internet hogar", "Servicios", "Transferencia", 35.00),
        ("29 Ago 2026", "Pago de arriendo", "Vivienda", "Transferencia", 350.00),
        ("21 Ago 2026", "Compra de ropa", "Ocio", "Tarjeta", 59.90),
        ("09 Ago 2026", "Medicinas", "Salud", "Efectivo", 19.75),
    ]
    conn.executemany(
        "INSERT INTO gastos (usuario_id, fecha, descripcion, categoria, metodo, monto) VALUES (?, ?, ?, ?, ?, ?)",
        [(uid, f, d, c, m, mo) for (f, d, c, m, mo) in gastos],
    )

    ingresos = [
        ("01 Nov 2026", "Freelance salario", "Salario", "Transferencia", 1005.00),
        ("31 Oct 2026", "Trabajo de diseño web", "Freelance", "Depósito", 42.00),
        ("30 Oct 2026", "Dinero de ahorros", "Intereses", "Efectivo", 33.00),
        ("27 Oct 2026", "Regalo de cumpleaños", "Bonos", "Efectivo", 28.00),
        ("26 Oct 2026", "Pago por asesoria", "Salario", "Transferencia", 30.00),
        ("25 Oct 2026", "Trabajo de la semana", "Salario", "Transferencia", 250.00),
        ("24 Oct 2026", "Cobro de una deuda", "Intereses", "Efectivo", 27.00),
        ("22 Oct 2026", "Proyecto de logotipo", "Freelance", "Transferencia", 180.00),
        ("20 Oct 2026", "Intereses de ahorro", "Intereses", "Depósito", 12.40),
        ("18 Oct 2026", "Bono por desempeño", "Bonos", "Transferencia", 150.00),
        ("15 Oct 2026", "Salario quincenal", "Salario", "Transferencia", 520.00),
        ("12 Oct 2026", "Clases particulares", "Freelance", "Efectivo", 60.00),
        ("09 Oct 2026", "Reembolso de gastos", "Bonos", "Depósito", 35.00),
        ("03 Oct 2026", "Salario quincenal", "Salario", "Transferencia", 520.00),
        ("30 Sep 2026", "Rendimiento de póliza", "Intereses", "Depósito", 58.30),
        ("25 Sep 2026", "Diseño de página web", "Freelance", "Transferencia", 240.00),
        ("20 Sep 2026", "Salario quincenal", "Salario", "Transferencia", 520.00),
        ("14 Sep 2026", "Venta de equipo usado", "Bonos", "Efectivo", 95.00),
        ("06 Sep 2026", "Salario quincenal", "Salario", "Transferencia", 520.00),
        ("28 Ago 2026", "Asesoría contable", "Freelance", "Depósito", 130.00),
        ("20 Ago 2026", "Salario quincenal", "Salario", "Transferencia", 520.00),
        ("15 Ago 2026", "Intereses de cuenta", "Intereses", "Depósito", 9.85),
        ("08 Ago 2026", "Bono de verano", "Bonos", "Transferencia", 200.00),
        ("02 Ago 2026", "Salario quincenal", "Salario", "Transferencia", 520.00),
    ]
    conn.executemany(
        "INSERT INTO ingresos (usuario_id, fecha, descripcion, categoria, metodo, monto) VALUES (?, ?, ?, ?, ?, ?)",
        [(uid, f, d, c, m, mo) for (f, d, c, m, mo) in ingresos],
    )

    presupuestos = [
        ("Alimentación", "Presupuesto Alimentación", 180.00, 250.00, 72, "Dentro del presupuesto", [0.086, 0.686, 0.38, 1]),
        ("Transporte", "Presupuesto Transporte", 90.00, 120.00, 75, "Dentro del presupuesto", [0.086, 0.686, 0.38, 1]),
        ("Vivienda", "Presupuesto Vivienda", 450.00, 500.00, 90, "Cerca del límite", [0.96, 0.62, 0.04, 1]),
        ("Salud", "Presupuesto Salud", 65.00, 100.00, 65, "Dentro del presupuesto", [0.086, 0.686, 0.38, 1]),
        ("Entretenimiento", "Presupuesto Entretenimiento", 115.00, 100.00, 115, "¡Presupuesto excedido!", [0.937, 0.267, 0.267, 1]),
        ("Servicios", "Presupuesto Servicios", 145.00, 200.00, 73, "Dentro del presupuesto", [0.086, 0.686, 0.38, 1]),
    ]
    conn.executemany(
        """
        INSERT INTO presupuestos (
            usuario_id, categoria, nombre, gastado, limite, porcentaje, estado, color_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [(uid, c, n, g, lim, pct, est, json.dumps(col)) for (c, n, g, lim, pct, est, col) in presupuestos],
    )

    inv_fija = [
        ("01 Nov 2026", "Poliza de Acumulación", "PRODUBANCO", "7%", "365", 0.00, 2000.00),
        ("31 Oct 2026", "Poliza de Acumulación", "BANCO GUAYAQUIL", "7%", "365", 0.00, 500.00),
        ("30 Oct 2026", "Certificado de Tesoreria", "BCE", "2,56%", "90", 12.50, 2500.00),
        ("29 Oct 2026", "Bonos del Estado", "Ministerio de Finanzas", "11,11%", "1460", 15.00, 1000.00),
        ("28 Oct 2026", "Certificado de Tesoreria", "BCE", "2,56%", "90", 12.50, 2500.00),
        ("20 Oct 2026", "Poliza de Acumulación", "BANCO PICHINCHA", "6,5%", "180", 0.00, 1500.00),
        ("14 Oct 2026", "Certificado de Tesoreria", "BCE", "2,56%", "90", 15.00, 3000.00),
        ("07 Oct 2026", "Bonos del Estado", "Ministerio de Finanzas", "11,11%", "1460", 12.00, 800.00),
        ("29 Sep 2026", "Poliza de Acumulación", "PRODUBANCO", "7%", "365", 0.00, 1200.00),
        ("21 Sep 2026", "Certificado de Depósito", "BANCO GUAYAQUIL", "5,75%", "120", 0.00, 700.00),
        ("12 Sep 2026", "Poliza de Acumulación", "BANCO PICHINCHA", "6,5%", "180", 0.00, 950.00),
        ("30 Ago 2026", "Certificado de Tesoreria", "BCE", "2,56%", "90", 11.00, 2200.00),
        ("22 Ago 2026", "Bonos del Estado", "Ministerio de Finanzas", "11,11%", "1460", 9.00, 600.00),
        ("11 Ago 2026", "Poliza de Acumulación", "PRODUBANCO", "7%", "365", 0.00, 1800.00),
        ("03 Ago 2026", "Certificado de Depósito", "BANCO GUAYAQUIL", "5,75%", "120", 0.00, 400.00),
    ]
    conn.executemany(
        "INSERT INTO inversiones_renta_fija (usuario_id, fecha, descripcion, entidad, tasa, dias, comision, monto) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(uid, f, d, e, t, di, co, mo) for (f, d, e, t, di, co, mo) in inv_fija],
    )

    inv_var = [
        ("01 Nov 2026", "FONDO DE INVERSIÓN COTIZADO ETF", "MERCAPITAL", 1.06, 300, 318.00, 70.00, 340.00),
        ("31 Oct 2026", "VERIZON", "XTB", 45.24, 3, 135.72, 70.00, 226.00),
        ("30 Oct 2026", "CORPORACION FAVORITA C.A", "MERCAPITAL", 2.07, 100, 270.00, 0.00, 81.90),
        ("29 Oct 2026", "BANCO DEL AUSTRO", "MERCAPITAL", 0.52, 300, 156.00, 70.00, 388.00),
        ("28 Oct 2026", "BlackBerry", "XTB", 8.19, 10, 81.90, 0.00, 135.72),
        ("21 Oct 2026", "TESLA", "XTB", 215.30, 2, 430.60, 3.50, 434.10),
        ("15 Oct 2026", "BANCO PICHINCHA", "MERCAPITAL", 0.31, 500, 155.00, 10.00, 165.00),
        ("08 Oct 2026", "APPLE", "XTB", 189.40, 2, 378.80, 3.50, 382.30),
        ("30 Sep 2026", "CORPORACION FAVORITA C.A", "MERCAPITAL", 2.07, 150, 310.50, 12.00, 322.50),
        ("23 Sep 2026", "ETF S&P 500", "XTB", 512.10, 1, 512.10, 0.00, 512.10),
        ("16 Sep 2026", "MICROSOFT", "XTB", 402.75, 1, 402.75, 3.50, 406.25),
        ("09 Sep 2026", "BANCO DEL AUSTRO", "MERCAPITAL", 0.52, 400, 208.00, 10.00, 218.00),
        ("26 Ago 2026", "NVIDIA", "XTB", 118.60, 3, 355.80, 3.50, 359.30),
        ("18 Ago 2026", "FONDO DE INVERSIÓN COTIZADO ETF", "MERCAPITAL", 1.06, 200, 212.00, 10.00, 222.00),
        ("06 Ago 2026", "AMAZON", "XTB", 176.20, 2, 352.40, 3.50, 355.90),
    ]
    conn.executemany(
        """
        INSERT INTO inversiones_renta_variable (
            usuario_id, fecha, accion, broker, costo, cantidad, monto, comision, costo_total
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [(uid, f, a, b, co, ca, mo, com, tot) for (f, a, b, co, ca, mo, com, tot) in inv_var],
    )


def inicializar_bd(ruta_bd: Optional[str] = None, sembrar_demo: bool = True) -> None:
    """Crea el esquema SQLite y opcionalmente inserta la cuenta demo inicial."""
    global _ruta_bd_activa
    if ruta_bd:
        establecer_ruta_bd(ruta_bd)
    elif not _ruta_bd_personalizada:
        _ruta_bd_activa = resolver_ruta_bd()
    with obtener_bd() as conn:
        conn.executescript(_ESQUEMA_SQL)
        if sembrar_demo:
            _sembrar_usuario_demo(conn)
