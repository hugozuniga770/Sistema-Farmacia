from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Registro, Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "nombre", "rol", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Farmacia", {"fields": ("nombre", "rol")}),)


@admin.register(Registro)
class RegistroAdmin(admin.ModelAdmin):
    list_display = ("momento", "usuario", "accion", "detalle")
    search_fields = ("accion", "detalle")
