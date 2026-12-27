from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Alerta, Producto


class InventarioTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.usuario = User.objects.create_user("ana", password="clave-de-prueba")
        self.client.force_authenticate(self.usuario)
        self.producto = Producto.objects.create(
            sku="A-1", nombre="Café", precio="10.00", stock=10, stock_minimo=3
        )

    def mover(self, tipo, cantidad):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                "/api/movimientos/",
                {"producto": self.producto.pk, "tipo": tipo, "cantidad": cantidad},
            )

    def test_salida_descuenta_stock(self):
        self.assertEqual(self.mover("salida", 4).status_code, 201)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 6)

    def test_no_permite_stock_negativo(self):
        self.assertEqual(self.mover("salida", 11).status_code, 400)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 10)

    def test_rechaza_cantidad_cero(self):
        self.assertEqual(self.mover("entrada", 0).status_code, 400)

    @patch("inventario.services.enviar_webhook")
    def test_alerta_unica_y_se_resuelve_al_reabastecer(self, webhook):
        self.mover("salida", 7)
        self.mover("salida", 1)
        self.assertEqual(Alerta.objects.filter(resuelta__isnull=True).count(), 1)
        webhook.assert_called_once()
        self.mover("entrada", 20)
        self.assertFalse(Alerta.objects.filter(resuelta__isnull=True).exists())

    @override_settings(ALERTA_WEBHOOK_URL="http://127.0.0.1:9/caido")
    def test_webhook_caido_no_rompe_el_movimiento(self):
        with self.assertLogs("inventario.services", "ERROR"):
            self.assertEqual(self.mover("salida", 8).status_code, 201)

    def test_stock_no_se_captura_directo(self):
        r = self.client.post(
            "/api/productos/", {"sku": "B-2", "nombre": "Té", "precio": "5", "stock": 99}
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["stock"], 0)

    def test_reporte(self):
        r = self.client.get("/api/reporte/")
        self.assertEqual(r.data["valor_inventario"], "100.00")

    def test_csv_neutraliza_formulas(self):
        self.producto.nombre = "=1+1"
        self.producto.save()
        self.assertIn("'=1+1", self.client.get("/api/reporte.csv").content.decode())

    def test_exige_autenticacion(self):
        self.client.force_authenticate(None)
        for ruta in ["productos", "movimientos", "alertas", "reporte"]:
            self.assertEqual(self.client.get(f"/api/{ruta}/").status_code, 401, ruta)

    def test_login_limita_intentos(self):
        self.client.force_authenticate(None)
        datos = {"username": "ana", "password": "mala"}
        codigos = [self.client.post("/api/login/", datos).status_code for _ in range(11)]
        self.assertEqual(codigos[-1], 429)
