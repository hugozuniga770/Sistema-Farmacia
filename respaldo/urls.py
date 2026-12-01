from django.urls import path

from . import views

app_name = "respaldo"
urlpatterns = [
    path("", views.sistema, name="sistema"),
    path("exportar/", views.exportar, name="exportar"),
    path("importar/", views.importar, name="importar"),
    path("copias/nueva/", views.crear_copia, name="crear_copia"),
    path("copias/<int:copia_id>/descargar/", views.descargar_copia, name="descargar_copia"),
    path("copias/<int:copia_id>/restaurar/", views.restaurar_copia, name="restaurar_copia"),
    path("borrar/", views.borrar_todo, name="borrar_todo"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("limpieza/", views.limpiar, name="limpiar"),
    path("copia-diaria/", views.copia_diaria, name="copia_diaria"),
]
