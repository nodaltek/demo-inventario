import json
import logging
import urllib.request

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Alerta, Movimiento, Producto

log = logging.getLogger(__name__)


class StockInsuficiente(Exception):
    pass


def enviar_webhook(texto):
    if not settings.ALERTA_WEBHOOK_URL:
        return
    peticion = urllib.request.Request(
        settings.ALERTA_WEBHOOK_URL,
        data=json.dumps({"text": texto}).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(peticion, timeout=3).close()
    except (OSError, ValueError):
        # Un aviso caído no debe deshacer ni romper el movimiento ya guardado.
        log.exception("No se pudo enviar la alerta")


@transaction.atomic
def registrar_movimiento(*, producto_id, tipo, cantidad, usuario):
    # El bloqueo de fila evita que dos salidas simultáneas dejen stock negativo.
    producto = Producto.objects.select_for_update().get(pk=producto_id)
    if tipo == Movimiento.SALIDA:
        if cantidad > producto.stock:
            raise StockInsuficiente(f"Solo hay {producto.stock} en existencia.")
        producto.stock -= cantidad
    else:
        producto.stock += cantidad
    producto.save(update_fields=["stock"])
    movimiento = Movimiento.objects.create(
        producto=producto,
        tipo=tipo,
        cantidad=cantidad,
        stock_resultante=producto.stock,
        usuario=usuario,
    )
    actualizar_alerta(producto)
    return movimiento


def actualizar_alerta(producto):
    """Una sola alerta abierta por producto; se cierra al reabastecer."""
    abiertas = producto.alertas.filter(resuelta__isnull=True)
    if not producto.bajo_minimo:
        abiertas.update(resuelta=timezone.now())
    elif not abiertas.exists():
        Alerta.objects.create(producto=producto, stock=producto.stock)
        texto = f"Stock bajo: {producto.nombre} ({producto.sku}), quedan {producto.stock}."
        transaction.on_commit(lambda: enviar_webhook(texto))
