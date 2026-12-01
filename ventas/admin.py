from django.contrib import admin

from .models import Turno, Venta

admin.site.register(Turno)


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = ("numero", "momento", "estado", "total", "metodo_pago", "usuario")
    search_fields = ("numero", "cliente_nit", "cliente_nombre")
    list_filter = ("estado", "metodo_pago", "documento")
