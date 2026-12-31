from .carrito import obtener_carrito


def carrito(request):
    """Expone el conteo del carrito en todas las plantillas."""
    data = obtener_carrito(request)
    count = 0
    for cantidad in data.values():
        try:
            count += int(cantidad)
        except (TypeError, ValueError):
            continue
    return {"carrito_cantidad": count}
