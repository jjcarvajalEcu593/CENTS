"""Pruebas de integración de los endpoints Flask + SQLite de CENTS."""

import os
import tempfile
import unittest

from app.main import crear_app


class TestApiFlaskSQLite(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.ruta_bd = self.tmp.name
        self.app = crear_app(ruta_bd=self.ruta_bd, sembrar_demo=True)
        self.client = self.app.test_client()

    def tearDown(self):
        try:
            os.remove(self.ruta_bd)
        except OSError:
            pass

    def test_raiz_y_dashboard(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["framework"], "Flask")
        self.assertEqual(r.get_json()["base_de_datos"], "SQLite (local)")

        dash = self.client.get("/api/dashboard")
        self.assertEqual(dash.status_code, 200)
        data = dash.get_json()
        self.assertEqual(data["total_gastado"], 1245.80)
        self.assertEqual(len(data["ultimos_movimientos"]), 5)

    def test_registro_persiste_credenciales_y_login_tras_reinicio(self):
        reg = self.client.post(
            "/api/auth/registro",
            json={
                "nombre_completo": "Ana Torres",
                "correo": "ana@gmail.com",
                "contrasena": "Password123",
                "confirmar_contrasena": "Password123",
                "acepta_terminos": True,
            },
        )
        self.assertEqual(reg.status_code, 201)
        token_reg = reg.get_json()["access_token"]

        # Crear gasto con el usuario recién registrado
        gasto_ana = self.client.post(
            "/api/gastos",
            headers={"Authorization": f"Bearer {token_reg}"},
            json={"descripcion": "Desayuno", "monto": 12.5, "categoria": "Alimentación", "metodo": "Efectivo"},
        )
        self.assertEqual(gasto_ana.status_code, 201)

        # Simular reinicio del servidor reabriendo la app sobre el mismo archivo SQLite
        app_reiniciada = crear_app(ruta_bd=self.ruta_bd, sembrar_demo=True)
        cliente_nuevo = app_reiniciada.test_client()

        # Login con el correo y contraseña guardados en SQLite
        login_ok = cliente_nuevo.post(
            "/api/auth/login",
            json={"correo": "ana@gmail.com", "contrasena": "Password123"},
        )
        self.assertEqual(login_ok.status_code, 200)
        token_login = login_ok.get_json()["access_token"]
        self.assertEqual(login_ok.get_json()["usuario"]["iniciales"], "AT")

        # Contraseña incorrecta rechazada
        login_mal = cliente_nuevo.post(
            "/api/auth/login",
            json={"correo": "ana@gmail.com", "contrasena": "Incorrecta1"},
        )
        self.assertEqual(login_mal.status_code, 401)

        # Verificar que sus datos y perfil persisten en SQLite
        headers = {"Authorization": f"Bearer {token_login}"}
        perfil = cliente_nuevo.get("/api/usuario/perfil", headers=headers)
        self.assertEqual(perfil.status_code, 200)
        self.assertEqual(perfil.get_json()["correo"], "ana@gmail.com")

        gastos_ana = cliente_nuevo.get("/api/gastos", headers=headers)
        self.assertEqual(gastos_ana.status_code, 200)
        self.assertEqual(gastos_ana.get_json()["total"], 1)
        self.assertEqual(gastos_ana.get_json()["items"][0]["descripcion"], "Desayuno")

        # Cerrar sesión revoca el token en SQLite
        logout = cliente_nuevo.post("/api/auth/logout", headers=headers)
        self.assertEqual(logout.status_code, 200)
        perfil_revocado = cliente_nuevo.get("/api/usuario/perfil", headers=headers)
        self.assertEqual(perfil_revocado.status_code, 401)

    def test_gastos_presupuestos_alertas_y_exportar_pdf(self):
        crear = self.client.post(
            "/api/gastos",
            json={
                "descripcion": "Compra grande supermercado",
                "monto": 100.0,
                "categoria": "Alimentación",
                "metodo": "Tarjeta",
                "fecha": "01/11/2026",
            },
        )
        self.assertEqual(crear.status_code, 201)
        data = crear.get_json()
        gasto_id = data["id"]
        self.assertEqual(data["fecha"], "01 Nov 2026")
        self.assertIsNotNone(data["alerta_presupuesto"])
        self.assertEqual(data["alerta_presupuesto"]["nivel"], "peligro")

        alertas = self.client.get("/api/presupuestos/alertas")
        self.assertEqual(alertas.status_code, 200)
        self.assertGreaterEqual(len(alertas.get_json()), 1)

        csv_resp = self.client.get("/api/gastos/exportar")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("Supermercado semanal", csv_resp.get_data(as_text=True))

        pdf_resp = self.client.get("/api/gastos/exportar?formato=pdf")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp.mimetype, "application/pdf")
        self.assertTrue(pdf_resp.data.startswith(b"%PDF-1.4"))

        del_resp = self.client.delete(f"/api/gastos/{gasto_id}")
        self.assertEqual(del_resp.status_code, 204)

    def test_ingresos_inversiones_configuracion_y_consejos(self):
        ing = self.client.post(
            "/api/ingresos",
            json={"descripcion": "Bono extra", "monto": 150.0, "categoria": "Bonos", "metodo": "Depósito"},
        )
        self.assertEqual(ing.status_code, 201)

        inv = self.client.get("/api/inversiones?entidad=PRODUBANCO")
        self.assertEqual(inv.status_code, 200)
        self.assertEqual(inv.get_json()["renta_fija"]["total"], 3)

        # Crear, validar y editar Renta Fija con comisión
        rf_bad = self.client.post(
            "/api/inversiones/renta-fija",
            json={
                "descripcion": "Póliza inválida",
                "entidad": "PRODUBANCO",
                "tasa": "7%",
                "dias": 365,
                "comision": -5.0,
                "monto": 1000.0,
            },
        )
        self.assertEqual(rf_bad.status_code, 422)

        rf_creada = self.client.post(
            "/api/inversiones/renta-fija",
            json={
                "descripcion": "Bono del Tesoro",
                "entidad": "BCE",
                "tasa": "6.5",
                "dias": 180,
                "comision": 14.25,
                "monto": 1500.0,
            },
        )
        self.assertEqual(rf_creada.status_code, 201)
        rf_data = rf_creada.get_json()
        self.assertEqual(rf_data["comision"], 14.25)
        self.assertEqual(rf_data["tasa"], "6.5%")

        rf_edit = self.client.put(
            f"/api/inversiones/renta-fija/{rf_data['id']}",
            json={"comision": 18.5, "monto": 1600.0},
        )
        self.assertEqual(rf_edit.status_code, 200)
        self.assertEqual(rf_edit.get_json()["comision"], 18.5)
        self.assertEqual(rf_edit.get_json()["monto"], 1600.0)

        rf_csv = self.client.get("/api/inversiones/exportar?formato=csv")
        self.assertEqual(rf_csv.status_code, 200)
        self.assertIn("18.50", rf_csv.get_data(as_text=True))

        rf_pdf = self.client.get("/api/inversiones/exportar?formato=pdf")
        self.assertEqual(rf_pdf.status_code, 200)
        self.assertTrue(rf_pdf.data.startswith(b"%PDF"))

        pref = self.client.put(
            "/api/configuracion/preferencias",
            json={"moneda": "EUR (€)", "tema": "oscuro"},
        )
        self.assertEqual(pref.status_code, 200)
        self.assertEqual(pref.get_json()["moneda"], "EUR (€)")
        self.assertEqual(pref.get_json()["tema"], "oscuro")

        consejos = self.client.get("/api/consejos?aleatorio=true")
        self.assertEqual(consejos.status_code, 200)
        self.assertEqual(len(consejos.get_json()["recomendaciones"]), 3)


if __name__ == "__main__":
    unittest.main()
