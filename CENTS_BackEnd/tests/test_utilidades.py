"""Pruebas unitarias para utilidades y seguridad (sin dependencias externas)."""

import unittest
from datetime import date

from app.core.seguridad import (
    crear_token_acceso,
    decodificar_token_acceso,
    hashear_contrasena,
    validar_fortaleza_contrasena,
    verificar_contrasena,
)
from app.core.utilidades import (
    a_numero,
    calcular_iniciales,
    formatear_fecha,
    generar_pdf_secciones,
    normalizar_fecha,
    paginar,
    parsear_fecha,
    parsear_filtro_mes,
)


class TestUtilidades(unittest.TestCase):
    def test_parsear_y_formatear_fechas(self):
        self.assertEqual(parsear_fecha("01 Nov 2026"), date(2026, 11, 1))
        self.assertEqual(parsear_fecha("01/11/2026"), date(2026, 11, 1))
        self.assertEqual(parsear_fecha("2026-11-01"), date(2026, 11, 1))
        self.assertEqual(formatear_fecha(date(2026, 11, 1)), "01 Nov 2026")
        self.assertEqual(normalizar_fecha("1/11/2026"), "01 Nov 2026")
        self.assertIsNone(parsear_fecha("fecha-invalida"))

    def test_parsear_filtro_mes(self):
        self.assertEqual(parsear_filtro_mes("2026-11"), (2026, 11))
        self.assertEqual(parsear_filtro_mes("11/2026"), (2026, 11))
        self.assertIsNone(parsear_filtro_mes(None))
        with self.assertRaises(ValueError):
            parsear_filtro_mes("2026-13")

    def test_a_numero_y_paginar(self):
        self.assertEqual(a_numero("$1,250.50"), 1250.50)
        self.assertEqual(a_numero("12,5"), 12.5)
        res = paginar(list(range(24)), pagina=2, tamano=10)
        self.assertEqual(res["items"], list(range(10, 20)))
        self.assertEqual(res["total_paginas"], 3)

    def test_iniciales(self):
        self.assertEqual(calcular_iniciales("Steven", "Guarnizo"), "SG")
        self.assertEqual(calcular_iniciales("", ""), "U")

    def test_generar_pdf_secciones(self):
        pdf = generar_pdf_secciones(
            titulo="CENTS - Prueba",
            subtitulo="Reporte de verificación",
            resumen=[("Registros", "1"), ("Total", "$ 10.00")],
            secciones=[
                {
                    "titulo": "Movimientos",
                    "columnas": [("FECHA", 100, "left", 12), ("MONTO", 100, "right", 12)],
                    "filas": [["01 Nov 2026", "$ 10.00"]],
                }
            ],
            usuario="Usuario1",
        )
        self.assertTrue(pdf.startswith(b"%PDF-1.4"))
        self.assertIn(b"%%EOF", pdf)


class TestSeguridad(unittest.TestCase):
    def test_hash_y_token(self):
        h = hashear_contrasena("Cents2026")
        self.assertTrue(verificar_contrasena("Cents2026", h))
        self.assertFalse(verificar_contrasena("OtraClave1", h))

        token = crear_token_acceso("FIN 2026 00128", "usuario@gmail.com")
        payload = decodificar_token_acceso(token)
        self.assertIsNotNone(payload)
        self.assertEqual(payload["sub"], "FIN 2026 00128")
        self.assertIsNone(decodificar_token_acceso(token + "x"))

    def test_fortaleza_contrasena(self):
        self.assertIsNotNone(validar_fortaleza_contrasena("abc123"))
        self.assertIsNotNone(validar_fortaleza_contrasena("sololetras"))
        self.assertIsNotNone(validar_fortaleza_contrasena("12345678"))
        self.assertIsNone(validar_fortaleza_contrasena("Cents2026"))


if __name__ == "__main__":
    unittest.main()
