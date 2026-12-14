# CENTS - Backend API (FastAPI)

Backend REST en **Python + FastAPI** diseñado a partir de las pantallas, formularios y reglas de negocio del proyecto **CENTS_FrontEnd**.

> **Nota de arquitectura**: Funciona completamente con almacenamiento en memoria inicializado con los datos semilla del frontend. El archivo `app/database.py` se mantiene libre para integrar la conexión a base de datos más adelante sin modificar routers ni contratos.

---

## 📁 Estructura del Proyecto

```text
CENTS_BackEnd/
├── README.md
├── requirements.txt
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── main.py                  # Instancia FastAPI y registro de routers
│   ├── database.py              # Reservado para la conexión a BD (sin implementar)
│   ├── core/
│   │   ├── config.py            # Parámetros generales de la API
│   │   ├── seguridad.py         # Hash PBKDF2-SHA256 y tokens HMAC-SHA256
│   │   ├── dependencias.py      # Resolución del usuario autenticado (o demo)
│   │   └── utilidades.py        # Fechas, números, paginación y exportación CSV
│   ├── models/
│   │   └── entidades.py         # Modelos de dominio en memoria y catálogos base
│   ├── repositories/
│   │   └── memoria.py           # Almacén en memoria con datos iniciales del frontend
│   ├── schemas/                 # Contratos Pydantic de entrada y salida
│   │   ├── auth.py
│   │   ├── usuario.py
│   │   ├── configuracion.py
│   │   ├── dashboard.py
│   │   ├── gasto.py
│   │   ├── ingreso.py
│   │   ├── presupuesto.py
│   │   ├── inversion.py
│   │   └── consejo.py
│   ├── services/                # Lógica de negocio por módulo
│   │   ├── auth_service.py
│   │   ├── usuario_service.py
│   │   ├── configuracion_service.py
│   │   ├── dashboard_service.py
│   │   ├── gasto_service.py
│   │   ├── ingreso_service.py
│   │   ├── presupuesto_service.py
│   │   └── inversion_service.py
│   └── routers/                 # Endpoints HTTP agrupados por recurso
│       ├── auth.py
│       ├── usuario.py
│       ├── configuracion.py
│       ├── dashboard.py
│       ├── gastos.py
│       ├── ingresos.py
│       ├── presupuestos.py
│       ├── categorias.py
│       ├── inversiones.py
│       └── consejos.py
└── tests/
    ├── test_utilidades.py
    └── test_api.py
```

---

## 🚀 Instalación y Ejecución

1. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
2. Inicia el servidor de desarrollo:
   ```bash
   uvicorn app.main:app --reload
   ```
3. Abre la documentación interactiva en Swagger UI:
   - `http://127.0.0.1:8000/docs`

---

## 🔗 Módulos y Endpoints Principales (`/api`)

- **Autenticación (`/api/auth`)**: `POST /login`, `POST /registro`, `POST /recuperar-contrasena`, `POST /cambiar-contrasena`, `POST /logout`
  - Usuario demo precargado: `usuario@gmail.com` / `Cents2026`
- **Usuario (`/api/usuario`)**: `GET /perfil`, `PUT /perfil`, `POST /foto`
- **Configuración (`/api/configuracion`)**: `GET /`, `PUT /preferencias`, `PUT /notificaciones`, `PUT /seguridad`, `GET /privacidad`
- **Dashboard (`/api/dashboard`)**: `GET /` (KPIs, distribución para donut, historial de 6 meses y últimos 5 movimientos)
- **Gastos (`/api/gastos`)**: `GET /` (búsqueda, mes, categoría, método, paginación), `GET /exportar?formato=csv|pdf`, `GET /{id}`, `POST /` (incluye alerta de presupuesto si aplica), `PUT /{id}`, `DELETE /{id}`
- **Ingresos (`/api/ingresos`)**: `GET /resumen`, `GET /`, `GET /exportar?formato=csv|pdf`, `GET /{id}`, `POST /`, `PUT /{id}`, `DELETE /{id}`
- **Presupuestos (`/api/presupuestos`)**: `GET /`, `GET /alertas`, `POST /`, `PUT /{id}`, `DELETE /{id}`
- **Categorías (`/api/categorias`)**: `GET /`, `POST /`, `DELETE /{nombre}`
- **Inversiones (`/api/inversiones`)**: `GET /` (Renta Fija y Variable con filtros y paginación independiente), `GET /exportar?formato=csv|pdf`, `POST/PUT/DELETE /renta-fija`, `POST/PUT/DELETE /renta-variable`
- **Consejos (`/api/consejos`)**: `GET /?aleatorio=false|true`

---

## 🧪 Pruebas

```bash
pytest
```
