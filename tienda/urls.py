from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "tienda"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("registro/", views.registro, name="registro"),
    path(
        "ingresar/",
        auth_views.LoginView.as_view(template_name="tienda/ingresar.html"),
        name="ingresar",
    ),
    path(
        "salir/",
        auth_views.LogoutView.as_view(next_page="tienda:inicio"),
        name="salir",
    ),
    path("mi-cuenta/", views.mi_cuenta, name="mi_cuenta"),
    path("catalogo/", views.catalogo, name="catalogo"),
    path("carrito/", views.ver_carrito, name="carrito"),
    path("carrito/agregar/<int:concepto_id>/", views.agregar_al_carrito, name="agregar_al_carrito"),
    path("carrito/actualizar/<int:concepto_id>/", views.actualizar_carrito, name="actualizar_carrito"),
    path("carrito/quitar/<int:concepto_id>/", views.quitar_del_carrito, name="quitar_del_carrito"),
    path("confirmar/", views.confirmar, name="confirmar"),
    path("ticket/<str:folio>/", views.ticket, name="ticket"),
]