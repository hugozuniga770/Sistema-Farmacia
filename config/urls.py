from django.contrib import admin
from django.urls import include, path

from respaldo import views as respaldo
from ventas import views as ventas

urlpatterns = [
    path("", ventas.inicio, name="inicio"),
    path("", include("cuentas.urls")),
    path("", include("ventas.urls")),
    path("inventario/", include("inventario.urls")),
    path("compras/", include("compras.urls")),
    path("clientes/", include("clientes.urls")),
    path("reportes/", include("reportes.urls")),
    path("sistema/", include("respaldo.urls")),
    path("salud/", respaldo.salud, name="salud"),
    path("admin/", admin.site.urls),
]
