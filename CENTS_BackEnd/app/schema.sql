-- CENTS - Esquema de referencia SQLite.
-- Sincronizado con `_ESQUEMA_SQL` en `app/database.py` y las consultas en `app/repositories/sqlite_repo.py`.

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
