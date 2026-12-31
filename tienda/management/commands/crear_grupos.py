from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


PERMISOS_ADMINISTRADOR = [
    "add_categoria", "change_categoria", "delete_categoria", "view_categoria",
    "add_unidadmedida", "change_unidadmedida", "delete_unidadmedida", "view_unidadmedida",
    "add_concepto", "change_concepto", "delete_concepto", "view_concepto",
    "change_venta", "view_venta", "view_detalleventa",
]


class Command(BaseCommand):
    help = "Crea los grupos administrador y cliente con sus permisos."

    def handle(self, *args, **options):
        administrador, _ = Group.objects.get_or_create(name="administrador")
        permisos = Permission.objects.filter(
            content_type__app_label="tienda",
            codename__in=PERMISOS_ADMINISTRADOR,
        )
        administrador.permissions.set(permisos)

        Group.objects.get_or_create(name="cliente")

        self.stdout.write(
            self.style.SUCCESS("Grupos administrador y cliente listos.")
        )
