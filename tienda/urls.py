from django.contrib.auth import views as auth_views
from django.urls import path

from . import views, panel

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
    path("panel/", panel.panel, name="panel"),
    path("panel/conceptos/", panel.conceptos, name="panel_conceptos"),
    path("panel/conceptos/nuevo/", panel.concepto_crear, name="panel_concepto_crear"),
    path("panel/conceptos/<int:concepto_id>/editar/", panel.concepto_editar, name="panel_concepto_editar"),
    path("panel/conceptos/<int:concepto_id>/activar-desactivar/", panel.concepto_activar_desactivar, name="panel_concepto_activar_desactivar"),
    path("panel/ventas/", panel.ventas, name="panel_ventas"),
    path("panel/ventas/exportar-csv/", panel.exportar_ventas_csv, name="panel_exportar_csv"),
]