import pytest
pytest.importorskip("kivy")
from estado_app import estado


def test_datos_de_ejemplo_y_paginas():
    assert len(estado.gastos) > 30 and len({g["id"] for g in estado.gastos}) == len(estado.gastos)


def test_crud_de_gastos_recalcula_derivados():
    antes = estado.total_gastado
    nuevo = estado.agregar_gasto("Prueba", 50.0, "Salud", "Tarjeta", "01/%02d/%d" % (__import__("datetime").date.today().month, __import__("datetime").date.today().year))
    assert round(estado.total_gastado - antes, 2) == 50.0
    estado.eliminar_gasto(nuevo["id"])
    assert round(estado.total_gastado - antes, 2) == 0.0


def test_categorias_y_presupuestos():
    assert estado.agregar_categoria("Mascotas", 120)
    assert not estado.agregar_categoria("mascotas")
    assert estado.existe_presupuesto("Mascotas")
    estado.eliminar_categoria("Mascotas")
    assert not estado.existe_categoria("Mascotas") and not estado.existe_presupuesto("Mascotas")
