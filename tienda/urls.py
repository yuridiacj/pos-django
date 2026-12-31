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
]