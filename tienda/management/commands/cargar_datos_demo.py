from decimal import Decimal

from django.core.management.base import BaseCommand

from tienda.models import Categoria, Concepto, UnidadMedida


# Unidades más comunes del catálogo c_ClaveUnidad del SAT (solo para la demo).
UNIDADES = [
    ("H87", "Pieza"),
    ("EA", "Elemento"),
    ("XBX", "Caja"),
    ("XPK", "Paquete"),
    ("SET", "Conjunto"),
    ("PR", "Par"),
    ("KGM", "Kilogramo"),
    ("GRM", "Gramo"),
    ("LTR", "Litro"),
    ("MLT", "Mililitro"),
    ("MTR", "Metro"),
    ("MTK", "Metro cuadrado"),
    ("E48", "Unidad de servicio"),
    ("ACT", "Actividad"),
    ("HUR", "Hora"),
    ("DAY", "Día"),
    ("MON", "Mes"),
]

CATEGORIAS = ["Bebidas", "Abarrotes", "Limpieza", "Servicios"]

# nombre, tipo, categoría, clave de unidad, precio, stock
CONCEPTOS = [
    ("Coca-Cola 600 ml", "producto", "Bebidas", "H87", "18.00", 24),
    ("Arroz 1 kg", "producto", "Abarrotes", "H87", "32.50", 15),
    ("Detergente 1 L", "producto", "Limpieza", "H87", "45.00", 8),
    ("Entrega a domicilio", "servicio", "Servicios", "ACT", "35.00", 0),
    ("Instalación básica", "servicio", "Servicios", "ACT", "250.00", 0),
]


class Command(BaseCommand):
    help = "Carga unidades de medida, categorías y conceptos de ejemplo."

    def handle(self, *args, **options):
        unidades = {}
        for clave, nombre in UNIDADES:
            unidad, _ = UnidadMedida.objects.update_or_create(
                clave=clave,
                defaults={"nombre": nombre, "activa": True},
            )
            unidades[clave] = unidad

        categorias = {}
        for nombre in CATEGORIAS:
            categoria, _ = Categoria.objects.update_or_create(
                nombre=nombre,
                defaults={"activa": True},
            )
            categorias[nombre] = categoria

        for nombre, tipo, categoria, clave_unidad, precio, stock in CONCEPTOS:
            Concepto.objects.update_or_create(
                nombre=nombre,
                defaults={
                    "tipo": tipo,
                    "categoria": categorias[categoria],
                    "unidad_medida": unidades[clave_unidad],
                    "precio": Decimal(precio),
                    "stock": stock,
                    "activo": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Datos demo cargados: {len(UNIDADES)} unidades, "
                f"{len(CATEGORIAS)} categorías y {len(CONCEPTOS)} conceptos."
            )
        )