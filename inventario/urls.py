from django.urls import path

from . import views

app_name = "inventario"
urlpatterns = [
    path("", views.lista, name="lista"),
    path("nuevo/", views.nuevo, name="nuevo"),
    path("conteo/", views.conteo, name="conteo"),
    path("costos/", views.costos, name="costos"),
    path("minimos/", views.minimos, name="minimos"),
    path("precios/", views.precios, name="precios"),
    path("exportar/", views.exportar, name="exportar"),
    path("vencimientos/", views.vencimientos, name="vencimientos"),
    path("<int:producto_id>/", views.detalle, name="detalle"),
    path("<int:producto_id>/editar/", views.api_editar, name="api_editar"),
]
