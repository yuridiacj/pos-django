import csv
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ConceptoForm
from .models import Concepto, DetalleVenta, Venta


def es_administrador(usuario):
    return usuario.is_authenticated and (
        usuario.is_superuser or usuario.groups.filter(name="administrador").exists()
    )

def administrador_requerido(vista):
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not es_administrador(request.user):
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return envoltura

@administrador_requerido
def panel(request):
    hoy = timezone.localdate()
    ventas_hoy = Venta.objects.filter(fecha__date=hoy, estado=Venta.Estado.COMPLETADA)
    contexto = {
        "ventas_hoy": ventas_hoy.count(),
        "total_hoy": ventas_hoy.aggregate(suma=Sum("total"))["suma"] or 0,
        "conceptos_activos": Concepto.objects.filter(activo=True).count(),
        "stock_bajo": Concepto.objects.filter(
            tipo=Concepto.Tipo.PRODUCTO, activo=True, stock__lte=5
        ).order_by("stock"),
        "ultimas_ventas": Venta.objects.select_related("cliente")[:5],
    }
    return render(request, "tienda/panel.html", contexto)


@administrador_requerido
def conceptos(request):
    lista = Concepto.objects.select_related("categoria", "unidad_medida")
    busqueda = request.GET.get("q", "").strip()
    if busqueda:
        lista = lista.filter(
            Q(nombre__icontains=busqueda) | Q(descripcion__icontains=busqueda)
        )
    return render(
        request,
        "tienda/panel_conceptos.html",
        {"conceptos": lista, "busqueda": busqueda},
    )


@administrador_requerido
def concepto_crear(request):
    if request.method == "POST":
        form = ConceptoForm(request.POST)
        if form.is_valid():
            concepto = form.save()
            messages.success(request, f"Concepto {concepto.nombre} creado.")
            return redirect("tienda:panel_conceptos")
    else:
        form = ConceptoForm()
    return render(
        request,
        "tienda/panel_concepto_form.html",
        {"form": form, "titulo": "Nuevo concepto"},
    )


@administrador_requerido
def concepto_editar(request, concepto_id):
    concepto = get_object_or_404(Concepto, id=concepto_id)
    if request.method == "POST":
        form = ConceptoForm(request.POST, instance=concepto)
        if form.is_valid():
            form.save()
            messages.success(request, f"Concepto {concepto.nombre} actualizado.")
            return redirect("tienda:panel_conceptos")
    else:
        form = ConceptoForm(instance=concepto)
    return render(
        request,
        "tienda/panel_concepto_form.html",
        {"form": form, "titulo": f"Editar {concepto.nombre}"},
    )


@administrador_requerido
@require_POST
def concepto_activar_desactivar(request, concepto_id):
    concepto = get_object_or_404(Concepto, id=concepto_id)
    concepto.activo = not concepto.activo
    concepto.save(update_fields=["activo", "actualizado_en"])
    estado = "activado" if concepto.activo else "desactivado"
    messages.success(request, f"{concepto.nombre} quedó {estado}.")
    return redirect("tienda:panel_conceptos")


@administrador_requerido
def ventas(request):
    lista = Venta.objects.select_related("cliente").annotate(
        partidas=Count("detalles")
    )
    estado = request.GET.get("estado", "")
    forma = request.GET.get("forma_pago", "")
    metodo = request.GET.get("metodo_pago", "")
    if estado:
        lista = lista.filter(estado=estado)
    if forma:
        lista = lista.filter(forma_pago=forma)
    if metodo:
        lista = lista.filter(metodo_pago=metodo)
    contexto = {
        "ventas": lista,
        "estados": Venta.Estado.choices,
        "formas": Venta.FormaPago.choices,
        "metodos": Venta.MetodoPago.choices,
        "estado": estado,
        "forma": forma,
        "metodo": metodo,
        "total_general": lista.aggregate(suma=Sum("total"))["suma"] or 0,
    }
    return render(request, "tienda/panel_ventas.html", contexto)


@administrador_requerido
def exportar_ventas_csv(request):
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    respuesta["Content-Disposition"] = 'attachment; filename="ventas.csv"'
    escritor = csv.writer(respuesta)
    escritor.writerow(
        [
            "folio", "fecha", "cliente", "estado", "forma_pago", "metodo_pago",
            "tipo", "concepto", "unidad_clave", "unidad", "cantidad",
            "precio_unitario", "importe", "subtotal_venta", "iva_venta", "total_venta",
        ]
    )
    detalles = (
        DetalleVenta.objects.select_related("venta", "venta__cliente")
        .order_by("venta__fecha", "venta__id", "id")
    )
    for detalle in detalles:
        venta = detalle.venta
        escritor.writerow(
            [
                venta.folio,
                timezone.localtime(venta.fecha).strftime("%Y-%m-%d %H:%M"),
                venta.cliente.username,
                venta.estado,
                venta.forma_pago,
                venta.metodo_pago,
                detalle.tipo,
                detalle.nombre,
                detalle.unidad_clave,
                detalle.unidad_nombre,
                detalle.cantidad,
                detalle.precio_unitario,
                detalle.importe,
                venta.subtotal,
                venta.iva,
                venta.total,
            ]
        )
    return respuesta