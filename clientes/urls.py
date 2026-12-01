from django.urls import path

from . import views

app_name = "clientes"
urlpatterns = [
    path("", views.lista, name="lista"),
    path("medicos/", views.medicos, name="medicos"),
    path("<int:cliente_id>/", views.detalle, name="detalle"),
]
