from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField(blank=True)
    activa = models.BooleanField(default=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "categoría"
        verbose_name_plural = "categorías"

    def __str__(self):
        return self.nombre


class UnidadMedida(models.Model):
    """Unidad en la que se vende un concepto, basada en el catálogo c_ClaveUnidad del SAT."""

    clave = models.CharField(max_length=10, unique=True)  # Clave SAT: H87, KGM, ACT...
    nombre = models.CharField(max_length=80)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "unidad de medida"
        verbose_name_plural = "unidades de medida"

    def __str__(self):
        return f"{self.clave} - {self.nombre}"


class Concepto(models.Model):
    """Todo lo que se puede vender: un producto con stock o un servicio sin stock."""

    class Tipo(models.TextChoices):
        PRODUCTO = "producto", "Producto"
        SERVICIO = "servicio", "Servicio"

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="conceptos",
    )
    unidad_medida = models.ForeignKey(
        UnidadMedida,
        on_delete=models.PROTECT,
        related_name="conceptos",
    )
    tipo = models.CharField(
        max_length=20,
        choices=Tipo.choices,
        default=Tipo.PRODUCTO,
    )
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    # Solo aplica a productos; un servicio siempre tiene stock 0.
    stock = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(tipo="producto")
                    | models.Q(tipo="servicio", stock=0)
                ),
                name="servicio_sin_stock",
            ),
        ]

    @property
    def es_producto(self):
        return self.tipo == self.Tipo.PRODUCTO

    @property
    def es_servicio(self):
        return self.tipo == self.Tipo.SERVICIO

    def __str__(self):
        return self.nombre

class Venta(models.Model):
    class Estado(models.TextChoices):
        COMPLETADA = "completada", "Completada"
        CANCELADA = "cancelada", "Cancelada"

    class FormaPago(models.TextChoices):
        # Claves del catálogo c_FormaPago del SAT (solo las más comunes para la demo).
        EFECTIVO = "01", "01 - Efectivo"
        TRANSFERENCIA = "03", "03 - Transferencia electrónica de fondos"
        TARJETA_CREDITO = "04", "04 - Tarjeta de crédito"
        TARJETA_DEBITO = "28", "28 - Tarjeta de débito"
        POR_DEFINIR = "99", "99 - Por definir"

    class MetodoPago(models.TextChoices):
        # Claves del catálogo c_MetodoPago del SAT.
        PUE = "PUE", "PUE - Pago en una sola exhibición"
        PPD = "PPD", "PPD - Pago en parcialidades o diferido"

    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ventas",
    )
    folio = models.CharField(max_length=20, unique=True)
    fecha = models.DateTimeField(auto_now_add=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    iva = models.DecimalField(max_digits=12, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.COMPLETADA,
    )
    forma_pago = models.CharField(
        max_length=2,
        choices=FormaPago.choices,
        default=FormaPago.EFECTIVO,
    )
    metodo_pago = models.CharField(
        max_length=3,
        choices=MetodoPago.choices,
        default=MetodoPago.PUE,
    )

    class Meta:
        ordering = ["-fecha"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (models.Q(metodo_pago="PUE") & ~models.Q(forma_pago="99"))
                    | models.Q(metodo_pago="PPD", forma_pago="99")
                ),
                name="forma_pago_segun_metodo_pago",
            ),
        ]

    def __str__(self):
        return f"Venta {self.folio}"


class DetalleVenta(models.Model):
    venta = models.ForeignKey(
        Venta,
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    concepto = models.ForeignKey(
        Concepto,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="detalles_venta",
    )
    # Tipo, nombre, unidad y precio guardados al momento de la venta:
    # si el catálogo cambia después, el ticket no cambia.
    tipo = models.CharField(max_length=20, choices=Concepto.Tipo.choices)
    nombre = models.CharField(max_length=120)
    unidad_clave = models.CharField(max_length=10)
    unidad_nombre = models.CharField(max_length=80)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    cantidad = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )
    importe = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.cantidad} x {self.nombre}"