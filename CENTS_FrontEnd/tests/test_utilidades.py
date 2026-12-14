from datetime import date
import utilidades as u


def test_parsear_fecha_acepta_varios_formatos():
    assert u.parsear_fecha("01 Nov 2026") == date(2026, 11, 1)
    assert u.parsear_fecha("01/11/2026") == date(2026, 11, 1)
    assert u.parsear_fecha("2026-11-01") == date(2026, 11, 1)
    assert u.parsear_fecha("31/02/2026") is None
    assert u.parsear_fecha("hola") is None


def test_formato_y_meses():
    assert u.formatear_fecha(date(2026, 8, 3)) == "03 Ago 2026"
    assert u.nombre_mes((2026, 12)) == "Diciembre 2026"
    assert u.restar_meses((2026, 2), 3) == (2025, 11)


def test_a_numero():
    assert u.a_numero("$1,250.50") == 1250.5
    assert u.a_numero("12,5") == 12.5
    try:
        u.a_numero("abc")
        assert False
    except ValueError:
        pass
