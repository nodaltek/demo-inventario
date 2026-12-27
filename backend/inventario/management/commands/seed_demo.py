import os

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from inventario.models import Producto
from inventario.services import actualizar_alerta

PRODUCTOS = [
    ("CAF-001", "Café en grano 1 kg", "320.00", 18, 5),
    ("VAS-012", "Vaso térmico 12 oz", "2.50", 400, 100),
    ("LEC-001", "Leche entera 1 L", "27.00", 9, 12),
    ("AZU-005", "Azúcar estándar 5 kg", "145.00", 6, 2),
    ("SER-100", "Servilletas, paquete de 500", "89.00", 14, 10),
]


class Command(BaseCommand):
    help = "Crea el usuario demo y productos ficticios (no duplica)."

    def handle(self, *args, **options):
        password = os.getenv("DEMO_PASSWORD")
        if not password:
            raise CommandError("Define DEMO_PASSWORD.")
        if not User.objects.filter(username="demo").exists():
            User.objects.create_user("demo", password=password)
        for sku, nombre, precio, stock, minimo in PRODUCTOS:
            producto, creado = Producto.objects.get_or_create(
                sku=sku,
                defaults=dict(nombre=nombre, precio=precio, stock=stock, stock_minimo=minimo),
            )
            if creado:
                actualizar_alerta(producto)
        self.stdout.write("Datos demo listos.")
