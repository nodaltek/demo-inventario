from django.conf import settings
from django.db import models


class Producto(models.Model):
    sku = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=120)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    stock_minimo = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["nombre"]

    @property
    def bajo_minimo(self):
        return self.stock <= self.stock_minimo


class Movimiento(models.Model):
    ENTRADA = "entrada"
    SALIDA = "salida"
    TIPOS = [(ENTRADA, "Entrada"), (SALIDA, "Salida")]

    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name="movimientos")
    tipo = models.CharField(max_length=7, choices=TIPOS)
    cantidad = models.PositiveIntegerField()
    stock_resultante = models.PositiveIntegerField()
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]


class Alerta(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="alertas")
    stock = models.PositiveIntegerField()
    creada = models.DateTimeField(auto_now_add=True)
    resuelta = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]
