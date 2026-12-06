from django.urls import path

from . import views

app_name = "compras"
urlpatterns = [
    path("", views.lista, name="lista"),
    path("nueva/", views.nueva, name="nueva"),
    path("desde-a-comprar/", views.desde_a_comprar, name="desde_a_comprar"),
    path("<int:compra_id>/", views.detalle, name="detalle"),
    path("producto-nuevo/", views.producto_nuevo, name="producto_nuevo"),
]
