from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import carrito as carrito_lib
from .forms import RegistroClienteForm, ConfirmarCompraForm
from .models import Categoria, Concepto, Venta
from .ventas import ErrorCompra, confirmar_compra

def inicio(request):
    return render(request, "tienda/inicio.html")


def registro(request):
    if request.user.is_authenticated:
        return redirect("tienda:mi_cuenta")
    if request.method == "POST":
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            grupo_cliente, _ = Group.objects.get_or_create(name="cliente")
            usuario.groups.add(grupo_cliente)
            login(request, usuario)
            messages.success(request, "Tu cuenta quedó creada. Bienvenido.")
            return redirect("tienda:mi_cuenta")
    else:
        form = RegistroClienteForm()
    return render(request, "tienda/registro.html", {"form": form})


@login_required
def mi_cuenta(request):
    ventas = Venta.objects.filter(cliente=request.user)
    return render(request, "tienda/mi_cuenta.html", {"ventas": ventas})


@login_required
def confirmar(request):
    partidas, subtotal, iva, total = carrito_lib.partidas_y_totales(request)
    if not partidas:
        messages.error(request, "Tu carrito está vacío.")
        return redirect("tienda:catalogo")
    if request.method == "POST":
        form = ConfirmarCompraForm(request.POST)
        if form.is_valid():
            try:
                venta = confirmar_compra(
                    cliente=request.user,
                    carrito=carrito_lib.obtener_carrito(request),
                    forma_pago=form.cleaned_data["forma_pago"],
                    metodo_pago=form.cleaned_data["metodo_pago"],
                )
            except ErrorCompra as error:
                messages.error(request, str(error))
                return redirect("tienda:carrito")
            carrito_lib.vaciar(request)
            messages.success(request, f"Compra confirmada. Folio {venta.folio}.")
            return redirect("tienda:ticket", folio=venta.folio)
    else:
        form = ConfirmarCompraForm()
    contexto = {
        "partidas": partidas,
        "subtotal": subtotal,
        "iva": iva,
        "total": total,
        "form": form,
    }
    return render(request, "tienda/confirmar.html", contexto)


@login_required
def ticket(request, folio):
    venta = get_object_or_404(
        Venta.objects.prefetch_related("detalles"),
        folio=folio,
        cliente=request.user,
    )
    return render(request, "tienda/ticket.html", {"venta": venta})


def catalogo(request):
    conceptos = Concepto.objects.filter(activo=True).select_related(
        "categoria", "unidad_medida"
    )
    busqueda = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "")
    tipo = request.GET.get("tipo", "")
    if busqueda:
        conceptos = conceptos.filter(
            Q(nombre__icontains=busqueda) | Q(descripcion__icontains=busqueda)
        )
    if categoria_id:
        conceptos = conceptos.filter(categoria_id=categoria_id)
    if tipo in (Concepto.Tipo.PRODUCTO, Concepto.Tipo.SERVICIO):
        conceptos = conceptos.filter(tipo=tipo)
    contexto = {
        "conceptos": conceptos,
        "categorias": Categoria.objects.filter(activa=True),
        "busqueda": busqueda,
        "categoria_id": categoria_id,
        "tipo": tipo,
    }
    return render(request, "tienda/catalogo.html", contexto)


def ver_carrito(request):
    partidas, subtotal, iva, total = carrito_lib.partidas_y_totales(request)
    contexto = {
        "partidas": partidas,
        "subtotal": subtotal,
        "iva": iva,
        "total": total,
    }
    return render(request, "tienda/carrito.html", contexto)


@require_POST
def agregar_al_carrito(request, concepto_id):
    concepto = get_object_or_404(Concepto, id=concepto_id, activo=True)
    try:
        cantidad = int(request.POST.get("cantidad", 1))
    except ValueError:
        cantidad = 1
    cantidad = max(cantidad, 1)
    ok, mensaje = carrito_lib.agregar(request, concepto, cantidad)
    if ok:
        messages.success(request, mensaje)
    else:
        messages.error(request, mensaje)
    return redirect("tienda:catalogo")


@require_POST
def actualizar_carrito(request, concepto_id):
    concepto = get_object_or_404(Concepto, id=concepto_id)
    try:
        cantidad = int(request.POST.get("cantidad", 0))
    except ValueError:
        cantidad = 0
    ok, mensaje = carrito_lib.actualizar(request, concepto, cantidad)
    if ok:
        messages.success(request, mensaje)
    else:
        messages.error(request, mensaje)
    return redirect("tienda:carrito")


@require_POST
def quitar_del_carrito(request, concepto_id):
    concepto = get_object_or_404(Concepto, id=concepto_id)
    carrito_lib.quitar(request, concepto)
    messages.success(request, f"{concepto.nombre} se quitó del carrito.")
    return redirect("tienda:carrito")