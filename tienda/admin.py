from django.contrib import admin

from .models import Categoria, Concepto, DetalleVenta, UnidadMedida, Venta


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "activa", "actualizada_en"]
    search_fields = ["nombre"]
    list_filter = ["activa"]


@admin.register(UnidadMedida)
class UnidadMedidaAdmin(admin.ModelAdmin):
    list_display = ["clave", "nombre", "activa"]
    search_fields = ["clave", "nombre"]
    list_filter = ["activa"]


@admin.register(Concepto)
class ConceptoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "tipo", "categoria", "unidad_medida", "precio", "stock", "activo"]
    search_fields = ["nombre", "descripcion"]
    list_filter = ["tipo", "categoria", "unidad_medida", "activo"]


class DetalleVentaInline(admin.TabularInline):
    model = DetalleVenta
    extra = 0
    readonly_fields = ["tipo", "nombre", "unidad_clave", "unidad_nombre", "precio_unitario", "cantidad", "importe"]


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = ["folio", "cliente", "fecha", "total", "estado", "forma_pago", "metodo_pago"]
    search_fields = ["folio", "cliente__username"]
    list_filter = ["estado", "forma_pago", "metodo_pago", "fecha"]
    inlines = [DetalleVentaInline]