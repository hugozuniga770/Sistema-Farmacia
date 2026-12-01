from django.contrib import admin

from .models import Lote, Movimiento, Producto

admin.site.register(Lote)
admin.site.register(Movimiento)


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "categoria", "stock", "costo", "precio", "activo", "es_servicio")
    search_fields = ("nombre", "compuestos", "codigo_barras")
    list_filter = ("activo", "es_servicio", "categoria")
