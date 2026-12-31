from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.shortcuts import redirect, render

from .forms import RegistroClienteForm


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
    return render(request, "tienda/mi_cuenta.html")