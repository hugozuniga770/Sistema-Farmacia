from django.contrib import admin

from .models import Cliente, Medico


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("nombre", "nit", "telefono", "actualizado")
    search_fields = ("nombre", "nit")


admin.site.register(Medico)
