import csv

from django.db import transaction
from django.db.models import DecimalField, F, Sum
from django.http import HttpResponse, JsonResponse
from rest_framework import generics, status
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import Alerta, Movimiento, Producto
from .serializers import AlertaSerializer, MovimientoSerializer, ProductoSerializer
from .services import StockInsuficiente, actualizar_alerta, registrar_movimiento


def salud(request):
    return JsonResponse({"estado": "ok"})


class Login(ObtainAuthToken):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class Productos(generics.ListCreateAPIView):
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        actualizar_alerta(serializer.save())


class Movimientos(generics.ListCreateAPIView):
    serializer_class = MovimientoSerializer

    def get_queryset(self):
        return Movimiento.objects.select_related("producto", "usuario")[:50]

    def create(self, request, *args, **kwargs):
        entrada = self.get_serializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        try:
            movimiento = registrar_movimiento(
                producto_id=datos["producto"].pk,
                tipo=datos["tipo"],
                cantidad=datos["cantidad"],
                usuario=request.user,
            )
        except StockInsuficiente as error:
            return Response({"cantidad": [str(error)]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(movimiento).data, status=status.HTTP_201_CREATED)


class Alertas(generics.ListAPIView):
    queryset = Alerta.objects.filter(resuelta__isnull=True).select_related("producto")
    serializer_class = AlertaSerializer


@api_view(["GET"])
def reporte(request):
    totales = Producto.objects.aggregate(
        unidades=Sum("stock"),
        valor=Sum(F("stock") * F("precio"), output_field=DecimalField()),
    )
    return Response(
        {
            "productos": Producto.objects.count(),
            "unidades": totales["unidades"] or 0,
            "valor_inventario": f"{totales['valor'] or 0:.2f}",
            "bajo_minimo": Producto.objects.filter(stock__lte=F("stock_minimo")).count(),
        }
    )


def celda_segura(texto):
    # Evita que Excel interprete como fórmula un texto capturado por un usuario.
    return f"'{texto}" if texto.startswith(("=", "+", "-", "@", "\t", "\r")) else texto


@api_view(["GET"])
def reporte_csv(request):
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
    respuesta["Content-Disposition"] = 'attachment; filename="inventario.csv"'
    respuesta.write("\ufeff")
    escritor = csv.writer(respuesta)
    escritor.writerow(["SKU", "Producto", "Precio", "Stock", "Mínimo", "Valor"])
    for p in Producto.objects.all():
        escritor.writerow(
            [celda_segura(p.sku), celda_segura(p.nombre), p.precio, p.stock,
             p.stock_minimo, p.precio * p.stock]
        )
    return respuesta
