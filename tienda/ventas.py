import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction

from .carrito import CENTAVOS, TASA_IVA
from .models import Concepto, DetalleVenta, Venta


class ErrorCompra(Exception):
    """Error de negocio al confirmar una compra."""


@transaction.atomic
def confirmar_compra(cliente, carrito, forma_pago, metodo_pago):
    if not carrito:
        raise ErrorCompra("Tu carrito está vacío.")

    # Bloquear las filas de los conceptos hasta terminar la transacción:
    # dos clientes no pueden vender el mismo último producto a la vez.
    conceptos = {
        concepto.id: concepto
        for concepto in Concepto.objects.select_for_update()
        .filter(id__in=carrito.keys())
        .select_related("unidad_medida")
        .order_by("id")
    }

    partidas = []
    subtotal = Decimal("0.00")
    for concepto_id, cantidad in carrito.items():
        concepto = conceptos.get(int(concepto_id))
        if concepto is None or not concepto.activo:
            raise ErrorCompra("Un concepto de tu carrito ya no está disponible.")
        if concepto.es_producto and cantidad > concepto.stock:
            raise ErrorCompra(
                f"Solo hay {concepto.stock} en existencia de {concepto.nombre}."
            )
        importe = (concepto.precio * cantidad).quantize(CENTAVOS)
        subtotal += importe
        partidas.append((concepto, cantidad, importe))

    iva = (subtotal * TASA_IVA).quantize(CENTAVOS, rounding=ROUND_HALF_UP)
    total = subtotal + iva

    venta = Venta.objects.create(
        cliente=cliente,
        folio=f"TMP-{uuid.uuid4().hex[:12]}",
        subtotal=subtotal,
        iva=iva,
        total=total,
        forma_pago=forma_pago,
        metodo_pago=metodo_pago,
    )
    venta.folio = f"V-{venta.id:06d}"
    venta.save(update_fields=["folio"])

    for concepto, cantidad, importe in partidas:
        DetalleVenta.objects.create(
            venta=venta,
            concepto=concepto,
            tipo=concepto.tipo,
            nombre=concepto.nombre,
            unidad_clave=concepto.unidad_medida.clave,
            unidad_nombre=concepto.unidad_medida.nombre,
            precio_unitario=concepto.precio,
            cantidad=cantidad,
            importe=importe,
        )
        if concepto.es_producto:
            concepto.stock -= cantidad
            concepto.save(update_fields=["stock", "actualizado_en"])

    return venta
