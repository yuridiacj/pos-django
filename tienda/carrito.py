from decimal import ROUND_HALF_UP, Decimal

from .models import Concepto

CLAVE_CARRITO = "carrito"
TASA_IVA = Decimal("0.16")
CENTAVOS = Decimal("0.01")


def _guardar(request, carrito):
    request.session[CLAVE_CARRITO] = carrito
    request.session.modified = True


def obtener_carrito(request):
    return request.session.get(CLAVE_CARRITO, {})


def agregar(request, concepto, cantidad=1):
    """Agrega un concepto. Regresa (ok, mensaje)."""
    if not concepto.activo:
        return False, "Ese concepto ya no está disponible."
    carrito = obtener_carrito(request)
    clave = str(concepto.id)
    nueva_cantidad = carrito.get(clave, 0) + cantidad
    if concepto.es_producto and nueva_cantidad > concepto.stock:
        return False, f"Solo hay {concepto.stock} en existencia de {concepto.nombre}."
    carrito[clave] = nueva_cantidad
    _guardar(request, carrito)
    return True, f"{concepto.nombre} se agregó al carrito."


def actualizar(request, concepto, cantidad):
    """Fija la cantidad de una partida. Cantidad 0 la quita."""
    carrito = obtener_carrito(request)
    clave = str(concepto.id)
    if cantidad <= 0:
        carrito.pop(clave, None)
        _guardar(request, carrito)
        return True, f"{concepto.nombre} se quitó del carrito."
    if concepto.es_producto and cantidad > concepto.stock:
        return False, f"Solo hay {concepto.stock} en existencia de {concepto.nombre}."
    carrito[clave] = cantidad
    _guardar(request, carrito)
    return True, "Carrito actualizado."


def quitar(request, concepto):
    carrito = obtener_carrito(request)
    carrito.pop(str(concepto.id), None)
    _guardar(request, carrito)


def vaciar(request):
    _guardar(request, {})


def partidas_y_totales(request):
    """Regresa (partidas, subtotal, iva, total) con precios actuales del catálogo."""
    carrito = obtener_carrito(request)
    conceptos = Concepto.objects.filter(id__in=carrito.keys(), activo=True).select_related(
        "categoria", "unidad_medida"
    )
    partidas = []
    subtotal = Decimal("0.00")
    for concepto in conceptos:
        cantidad = carrito[str(concepto.id)]
        importe = (concepto.precio * cantidad).quantize(CENTAVOS)
        subtotal += importe
        partidas.append(
            {"concepto": concepto, "cantidad": cantidad, "importe": importe}
        )
    iva = (subtotal * TASA_IVA).quantize(CENTAVOS, rounding=ROUND_HALF_UP)
    total = subtotal + iva
    return partidas, subtotal, iva, total