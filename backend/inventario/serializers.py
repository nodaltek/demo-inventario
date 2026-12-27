from rest_framework import serializers

from .models import Alerta, Movimiento, Producto


class ProductoSerializer(serializers.ModelSerializer):
    bajo_minimo = serializers.BooleanField(read_only=True)
    precio = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)

    class Meta:
        model = Producto
        fields = ["id", "sku", "nombre", "precio", "stock", "stock_minimo", "bajo_minimo"]
        # El stock solo cambia mediante movimientos, para que quede rastro.
        read_only_fields = ["stock"]


class MovimientoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)
    usuario = serializers.CharField(source="usuario.username", read_only=True)
    cantidad = serializers.IntegerField(min_value=1, max_value=1_000_000)

    class Meta:
        model = Movimiento
        fields = [
            "id", "producto", "producto_nombre", "tipo", "cantidad",
            "stock_resultante", "usuario", "creado",
        ]
        read_only_fields = ["stock_resultante", "creado"]


class AlertaSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="producto.nombre", read_only=True)
    sku = serializers.CharField(source="producto.sku", read_only=True)

    class Meta:
        model = Alerta
        fields = ["id", "producto", "producto_nombre", "sku", "stock", "creada"]
