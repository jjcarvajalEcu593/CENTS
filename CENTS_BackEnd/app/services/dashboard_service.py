"""Servicio del dashboard principal y consejos diarios/aleatorios sobre SQLite."""

import random
from collections import defaultdict
from datetime import date
from typing import List

from app.core.errores import ErrorAPI
from app.core.utilidades import MESES_ABREV, fecha_orden, mes_de
from app.database import obtener_bd
from app.repositories import sqlite_repo
from app.services.gasto_service import _row_a_gasto

CONSEJOS_PROYECTO = [
    {
        "titulo": "Revisa tus presupuestos cada semana",
        "descripcion": "Revisa tus gastos cada semana en Presupuestos para mantener tus límites por categoría. Pequeñas revisiones evitan excedentes a fin de mes.",
        "icono": "lightbulb-on-outline",
        "modulo": "Presupuestos",
    },
    {
        "titulo": "Atiende las alertas al 85% del límite",
        "descripcion": "Cuando una categoría pase a «Cerca del límite» (85%), pospón compras no urgentes hasta el próximo mes para no sobrepasar tu presupuesto.",
        "icono": "alert-circle-outline",
        "modulo": "Presupuestos",
    },
    {
        "titulo": "Controla los gastos hormiga",
        "descripcion": "Registra cafés, snacks y traslados cortos en Gastos usando el método Efectivo; identificar consumos pequeños mejora tu promedio diario.",
        "icono": "magnify",
        "modulo": "Gastos",
    },
    {
        "titulo": "Equilibra Renta Fija y Renta Variable",
        "descripcion": "Combina pólizas o certificados BCE de Renta Fija con ETFs o acciones de Renta Variable para proteger tu liquidez sin frenar tu crecimiento.",
        "icono": "trending-up",
        "modulo": "Inversiones",
    },
    {
        "titulo": "Vigila comisiones en Renta Variable",
        "descripcion": "En Inversiones de Renta Variable, compara el costo total frente a la comisión del broker; agrupar aportes reduce el impacto de comisiones fijas.",
        "icono": "scale-balance",
        "modulo": "Inversiones",
    },
    {
        "titulo": "Automatiza tu ahorro al recibir ingresos",
        "descripcion": "Cada vez que registres un Salario o Freelance en Ingresos, aparta primero un porcentaje fijo antes de asignarlo a tus categorías de gasto.",
        "icono": "piggy-bank-outline",
        "modulo": "Ingresos",
    },
    {
        "titulo": "Usa el gráfico de Donut para detectar fugas",
        "descripcion": "Si tu mayor categoría en el Panel financiero supera el 35% de tus consumos, revisa sus movimientos y ajusta su límite mensual.",
        "icono": "chart-pie",
        "modulo": "Inicio",
    },
    {
        "titulo": "Compara tus últimos 6 meses",
        "descripcion": "Observa la barra mensual del Dashboard para detectar picos estacionales y anticipar meses con gastos fuertes como arriendo o servicios.",
        "icono": "chart-bar",
        "modulo": "Inicio",
    },
    {
        "titulo": "Exporta tu historial en PDF cada fin de mes",
        "descripcion": "Usa «Exportar historial» en Gastos e Inversiones para guardar un respaldo en PDF y evaluar tus metas financieras con claridad.",
        "icono": "file-pdf-box",
        "modulo": "Gastos",
    },
    {
        "titulo": "Crea categorías específicas con límite",
        "descripcion": "Si notas varios gastos bajo «Ocio» o «Vivienda», crea una categoría propia con límite mensual en Presupuestos para tener mayor control.",
        "icono": "tag-plus-outline",
        "modulo": "Presupuestos",
    },
    {
        "titulo": "Construye un fondo de emergencia",
        "descripcion": "Procura que tus ingresos del mes actual superen tus gastos y destina ese excedente a instrumentos líquidos como certificados a 90 días.",
        "icono": "shield-check-outline",
        "modulo": "Inversiones",
    },
    {
        "titulo": "Separa tus métodos de pago",
        "descripcion": "Filtra tus movimientos por Tarjeta, Efectivo o Transferencia en Gastos para saber exactamente qué canal concentra más salidas de dinero.",
        "icono": "credit-card-outline",
        "modulo": "Gastos",
    },
]


def obtener_dashboard(user_id: str) -> dict:
    with obtener_bd() as conn:
        usuario = sqlite_repo.obtener_usuario_por_id(conn, user_id)
        if usuario is None:
            raise ErrorAPI(404, "Usuario no encontrado.")
        rows = conn.execute("SELECT * FROM gastos WHERE usuario_id = ?", (user_id,)).fetchall()
        gastos = [_row_a_gasto(r) for r in rows]

    gastos_ordenados = sorted(gastos, key=lambda r: (fecha_orden(r["fecha"]), r["id"]), reverse=True)

    por_categoria = defaultdict(float)
    por_mes = defaultdict(float)
    for g in gastos:
        por_categoria[g["categoria"]] += g["monto"]
        clave = mes_de(g["fecha"])
        if clave:
            por_mes[clave] += g["monto"]

    total_real_gastos = sum(por_categoria.values())
    categorias_ordenadas = sorted(por_categoria.items(), key=lambda x: x[1], reverse=True)

    segmentos = []
    if total_real_gastos > 0:
        principales = categorias_ordenadas[:3]
        otros_monto = sum(m for _, m in categorias_ordenadas[3:])
        for cat, monto in principales:
            segmentos.append({
                "categoria": cat,
                "monto": round(monto, 2),
                "porcentaje": round((monto / total_real_gastos) * 100),
            })
        if otros_monto > 0:
            segmentos.append({
                "categoria": "Otros",
                "monto": round(otros_monto, 2),
                "porcentaje": round((otros_monto / total_real_gastos) * 100),
            })

    mayor_cat = categorias_ordenadas[0][0] if categorias_ordenadas else "Sin gastos"
    mayor_pct = round((categorias_ordenadas[0][1] / total_real_gastos) * 100) if total_real_gastos > 0 else 0

    meses_ordenados = sorted(por_mes.keys())[-6:]
    historial: List[dict] = [
        {
            "mes": MESES_ABREV[m - 1],
            "anio": a,
            "numero_mes": m,
            "total": round(por_mes[(a, m)], 2),
        }
        for (a, m) in meses_ordenados
    ]

    variacion = 0.0
    if len(meses_ordenados) >= 2:
        prev = por_mes[meses_ordenados[-2]]
        curr = por_mes[meses_ordenados[-1]]
        if prev > 0:
            variacion = round(((curr - prev) / prev) * 100, 1)

    total_gastado = round(float(usuario["total_gastado"]), 2)
    presupuesto_total = round(float(usuario["presupuesto_total"]), 2)
    return {
        "total_gastado": total_gastado,
        "presupuesto_total": presupuesto_total,
        "presupuesto_restante": round(presupuesto_total - total_gastado, 2),
        "gasto_promedio_diario": round(float(usuario["gasto_promedio_diario"]), 2),
        "mayor_categoria": mayor_cat,
        "mayor_categoria_porcentaje": mayor_pct,
        "variacion_mes_anterior_pct": variacion,
        "gastos_por_categoria": segmentos,
        "historial_mensual": historial,
        "ultimos_movimientos": gastos_ordenados[:5],
    }


def obtener_consejos(aleatorio: bool = False) -> dict:
    orden = list(range(len(CONSEJOS_PROYECTO)))
    if aleatorio:
        random.shuffle(orden)
    else:
        random.Random(date.today().toordinal()).shuffle(orden)
    return {
        "consejo_del_dia": dict(CONSEJOS_PROYECTO[orden[0]]),
        "recomendaciones": [dict(CONSEJOS_PROYECTO[i]) for i in orden[1:4]],
    }
