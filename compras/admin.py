from django.contrib import admin

from .models import Compra, Proveedor

admin.site.register(Proveedor)
admin.site.register(Compra)
